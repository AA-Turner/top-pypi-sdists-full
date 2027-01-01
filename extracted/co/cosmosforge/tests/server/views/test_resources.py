from types import SimpleNamespace
from cosmosforge.server.views import overview
from cosmosforge.server.views.resources import kubernetes as k


def test_root_and_data_are_measured_independently(monkeypatch):
    monkeypatch.setattr(overview.time,'sleep',lambda _:None)
    def disk(path):
        return SimpleNamespace(total=1000,used=200 if str(path)=='/' else 800,free=800 if str(path)=='/' else 200)
    monkeypatch.setattr(overview.shutil,'disk_usage',disk)
    resources=overview._local_resources()
    assert resources['disks']['/']['used_percent']==20
    assert resources['disks']['/data']['used_percent']==80
    assert resources['disks']['/data']['available_bytes']==200


def test_quantities_and_node_metrics_are_separate_from_quota(monkeypatch):
    node={'metadata':{'name':'n1'},'status':{'capacity':{'cpu':'8','memory':'16Gi','pods':'110'},
        'allocatable':{'cpu':'7500m','memory':'15Gi','pods':'100'},'conditions':[{'type':'Ready','status':'True'}]}}
    def get(base,args):
        if args[:2]==['get','nodes']: return {'items':[node]},None
        if 'resourcequota' in args: return {'items':[{'metadata':{'name':'q'},'status':{'hard':{'requests.cpu':'20'},'used':{'requests.cpu':'2'}}}]},None
        if args[-1].endswith('/nodes'): return {'items':[{'metadata':{'name':'n1'},'usage':{'cpu':'1250000000n','memory':'2Gi'},'timestamp':'now'}]},None
        return {'items':[]},None
    monkeypatch.setattr(k,'_get',get)
    value=k.collect({'kubeconfig':'test','namespace':'ns'})
    assert value['nodes']['usage']['cpu_cores']==1.25
    assert value['nodes']['capacity']['memory_bytes']==16*1024**3
    assert value['nodes']['allocatable']['cpu_cores']==7.5
    assert value['quotas'][0]['resources']['requests.cpu']['hard']==20
    assert value['namespace_usage']['usage']['cpu_cores']==0


def test_forbidden_metrics_are_unknown_not_zero(monkeypatch):
    monkeypatch.setattr(k,'_get',lambda base,args:(None,'permission_denied'))
    value=k.collect({'kubeconfig':'test','namespace':'ns'})
    assert value['nodes'] is None
    assert value['namespace_usage'] is None
    assert value['unavailable']['node_metrics']=='permission_denied'


def test_partial_metrics_do_not_claim_cluster_total(monkeypatch):
    nodes=[{'metadata':{'name':name},'status':{'capacity':{'cpu':'4'},'allocatable':{'cpu':'4'}}} for name in ['a','b']]
    def get(base,args):
        if args[:2]==['get','nodes']: return {'items':nodes},None
        if args[-1].endswith('/nodes'): return {'items':[{'metadata':{'name':'a'},'usage':{'cpu':'1'},'timestamp':'now'}]},None
        return {'items':[]},None
    monkeypatch.setattr(k,'_get',get)
    value=k.collect({'kubeconfig':'test','namespace':'ns'})
    assert value['nodes']['usage'] is None
    assert value['nodes']['metrics_nodes']==1


def test_pod_usage_remains_visible_with_partial_coverage_and_no_node_access(monkeypatch):
    def get(base, args):
        if 'get' in args and 'pods' in args:
            return {'items': [
                {'metadata': {'name': 'running'}, 'status': {'phase': 'Running'}},
                {'metadata': {'name': 'pending'}, 'status': {'phase': 'Pending'}},
            ]}, None
        if args[-1].endswith('/pods'):
            return {'items': [{'metadata': {'name': 'running'}, 'timestamp': 'now',
                               'containers': [{'usage': {'cpu': '750m', 'memory': '1Gi'}}]}]}, None
        return None, 'permission_denied'

    monkeypatch.setattr(k, '_get', get)
    value = k.collect({'kubeconfig': 'test', 'namespace': 'ns'})
    assert value['nodes'] is None
    usage = value['namespace_usage']
    assert usage['usage'] is None
    assert usage['sampled_usage']['cpu_cores'] == 0.75
    assert (usage['metrics_pods'], usage['active_pods']) == (1, 2)
