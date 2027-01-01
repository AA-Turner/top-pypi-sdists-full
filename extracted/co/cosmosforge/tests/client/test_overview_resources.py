from io import StringIO
from rich.console import Console
from cosmosforge.client.commands.overview import _cluster


def test_unavailable_nodes_do_not_show_quota_as_actual_usage():
    stream=StringIO(); console=Console(file=stream,width=200)
    _cluster(console,{'nodes':None,'namespace':'ns','namespace_usage':None,
        'quotas':[{'name':'q','resources':{'requests.cpu':{'used':2,'hard':768}}}],
        'unavailable':{'nodes':'permission_denied'}})
    output=stream.getvalue()
    assert 'physical resources: n/a' in output
    assert 'CPU requests 2/768 cores' in output
    assert 'permission_denied' in output
