import io
import json
import os
import tarfile
import threading
from pathlib import Path
import pytest
from fastapi.testclient import TestClient
from cosmosforge import config
from cosmosforge.server import api, store
from cosmosforge.server.queue import job_queue
from cosmosforge.server.storage import state, usage, operations


@pytest.fixture
def service(tmp_path, monkeypatch):
    root=tmp_path/'server'
    monkeypatch.setattr(config,'SERVER_ROOT',root)
    monkeypatch.setattr(config,'USERS_DIR',root/'users')
    monkeypatch.setattr(config,'RUNS_DIR',root/'runs')
    monkeypatch.setenv('COSMOSFORGE_STORAGE_WORKER','0')
    monkeypatch.setattr(api,'_auth',lambda t: t or 'alice')
    state.write(root/'storage-policy.json',{'free_reserve_bytes':0})
    return TestClient(api.app)


def task(name='batch/task', owner='alice', data=b'dataset'):
    path=config.task_dir(owner,name); (path/'task').mkdir(parents=True)
    (path/'task/task.toml').write_text('')
    (path/'task/instruction.md').write_text('Original task instructions')
    (path/'task/data.bin').write_bytes(data)
    state.write(path/'upload.json',{'user':owner,'task_id':name,'size_bytes':len(data)})
    return path


def run(ident='run-one', owner='alice', task_id='batch/task', done=True):
    store.save_run_meta(ident,{'user':owner,'task_id':task_id,'task_ids':[task_id], 'kind':'rollout','n':2,'state':'queued'})
    job_queue.submit(ident,owner,[task_id],'rollout',{'n':2})
    report={'task_id':task_id,'kind':'rollout','n':2,'trials':[{'index':1,'reward':1.0,'trace':'old'},{'index':2,'reward':0.0}], 'best_at_n':1,'mean_at_n':0.5,'pass_at_n':1,
            'checks':[{'name':'rubrics','harbor_report':{'explanation':'full rubric reasoning'}}]}
    if done:
        from cosmosforge.server.queue.sqlite_queue import _connect
        rel=store.save_task_report(ident,0,report)
        with _connect() as db:
            db.execute("UPDATE jobs SET state='done',report_path=?,passed=1,finished_at=? WHERE run_id=?",(rel,1,ident))
    artifact=config.run_dir(ident)/'harbor/task/attempt/trial'
    artifact.mkdir(parents=True)
    (artifact/'result.json').write_text(json.dumps({'verifier_result':{'rewards':{'reward':1}}}))
    (artifact/'trace.log').write_bytes(b'large trace'*10000)
    return report


def delete(client,kind,ident,cascade=False):
    p=client.post('/storage/deletion-plans',json={'kind':kind,'ids':[ident],'cascade':cascade})
    assert p.status_code==200,p.text
    r=client.post('/storage/deletions',json={'plan_id':p.json()['plan_id']})
    assert r.status_code==202,r.text
    operations.process(r.json()['operation_id'])
    return client.get(r.headers['location']).json(),p.json(),r


def test_archive_preserves_scores_and_full_rubrics(service):
    task(); original=run()
    result,plan,response=delete(service,'run','run-one')
    assert result['state']=='completed',result
    assert result['reclaimed_bytes']>0
    out=service.get('/runs/run-one').json()
    assert out['report']['trials'][0]['reward']==1
    assert out['report']['trials'][1]['reward']==0
    assert out['report']['checks']==original['checks']
    assert out['report']['mean_at_n']==0.5
    assert out['report']['trials'][0]['trace'] is None
    assert 'run-one' not in service.get('/runs').json()
    assert 'run-one' in service.get('/runs?include_archived=true').json()
    assert service.get('/runs/run-one/trace?task_id=batch/task').status_code==410
    assert service.get('/runs/run-one/core').status_code==200
    evidence=service.get('/runs/run-one/core').json()['files']
    assert any('result.json' in e['original_path'] for e in evidence)
    assert service.get('/runs/run-one/core/files/'+evidence[0]['id']).status_code==200
    repeat=service.post('/storage/deletions',json={'plan_id':plan['plan_id']})
    assert repeat.json()['operation_id']==response.json()['operation_id']


def test_task_and_folder_keep_history_and_do_not_delete_runs(service):
    task(); run()
    op,_,_=delete(service,'folder','batch',True)
    assert op['state']=='completed',op
    assert not config.folder_dir('alice','batch').exists()
    assert service.get('/runs/run-one').json()['report']['mean_at_n']==0.5
    assert (config.run_dir('run-one')/'core/snapshot.json').is_file()
    assert (config.run_dir('run-one')/'harbor').exists()


def test_active_and_other_owner_denied(service):
    task(); run(done=False)
    p=service.post('/storage/deletion-plans',json={'kind':'task','ids':['batch/task']}).json()
    assert not p['eligible']
    assert service.post('/storage/deletions',json={'plan_id':p['plan_id']}).status_code==409
    assert service.post('/storage/deletion-plans',json={'kind':'run','ids':['run-one']},headers={'x-token':'bob'}).status_code==404
    assert service.get('/storage/operations/unknown',headers={'x-token':'bob'}).status_code==404
    assert service.post('/storage/deletion-plans',json={'kind':'task','ids':['../alice']}).status_code==422


def test_changed_folder_invalidates_plan(service):
    task()
    p=service.post('/storage/deletion-plans',json={'kind':'folder','ids':['batch'],'cascade':True}).json()
    task('batch/new')
    assert service.post('/storage/deletions',json={'plan_id':p['plan_id']}).status_code==409
    assert config.task_dir('alice','batch/new').exists()


def test_missing_core_blocks_before_deletion_and_retry(service):
    task(); run()
    report=config.run_dir('run-one')/'reports/000000.json'
    contents=report.read_bytes(); report.unlink()
    op,_,_=delete(service,'run','run-one')
    assert op['state']=='failed'
    assert (config.run_dir('run-one')/'harbor').exists()
    report.write_bytes(contents)
    assert service.post('/storage/operations/'+op['operation_id']+'/retry').status_code==202
    operations.process(op['operation_id'])
    assert service.get('/storage/operations/'+op['operation_id']).json()['state']=='completed'


def test_inode_accounting_and_shared_delete(service):
    first=task(); second=task('other/task')
    (second/'task/data.bin').unlink()
    os.link(first/'task/data.bin',second/'task/data.bin')
    before=usage.summary('alice',refresh=True)['charged_bytes']
    op,_,_=delete(service,'task','batch/task')
    assert (second/'task/data.bin').read_bytes()==b'dataset'
    after=usage.summary('alice',refresh=True)['charged_bytes']
    assert before-after==op['reclaimed_bytes']


def test_quota_reservations_and_active_runs_preserved(service):
    task(); run(done=False)
    info=usage.summary('alice',True)
    assert info['quota_bytes']==100*1024**3
    state.write(config.SERVER_ROOT/'storage-policy.json',{'quota_bytes':info['charged_bytes']+4096,'free_reserve_bytes':0})
    usage.reserve('alice','upload-one',4096)
    with pytest.raises(Exception) as exc: usage.reserve('alice','upload-two',4096)
    assert exc.value.status_code==409
    assert service.get('/runs/run-one').json()['state']=='queued'
    usage.release('alice','upload-one')
    assert usage.reserve('alice','upload-two',4096)==4096


def test_symlink_target_rejected(service,tmp_path):
    outside=tmp_path/'outside'; outside.mkdir(); (outside/'important').write_text('keep')
    root=config.folder_dir('alice','batch'); root.parent.mkdir(parents=True)
    root.symlink_to(outside,target_is_directory=True)
    response=service.post('/storage/deletion-plans',json={'kind':'folder','ids':['batch'],'cascade':True})
    assert response.status_code==409
    assert (outside/'important').read_text()=='keep'


def test_upload_limits(service):
    state.write(config.SERVER_ROOT/'storage-policy.json',{'free_reserve_bytes':0,'expanded_bytes':8192})
    stream=io.BytesIO()
    with tarfile.open(fileobj=stream,mode='w:gz') as tar:
        info=tarfile.TarInfo('big'); info.size=100000
        tar.addfile(info,io.BytesIO(b'x'*info.size))
    response=service.post('/tasks',files={'file':('task.tar.gz',stream.getvalue())})
    assert response.status_code==413,response.text
    assert not list((config.SERVER_ROOT/'incoming').glob('*.tar.gz'))
    assert usage.summary('alice')['reserved_bytes']==0


def test_crash_after_core_copy_resumes_without_losing_scores(service,monkeypatch):
    task(); original=run()
    p=operations.plan('alice','run',['run-one'])
    op=operations.execute('alice',p['plan_id'])
    real=Path.unlink; failed=False
    def broken(path,*args,**kwargs):
        nonlocal failed
        if path.name=='trace.log' and not failed:
            failed=True; raise OSError('simulated crash')
        return real(path,*args,**kwargs)
    monkeypatch.setattr(Path,'unlink',broken)
    operations.process(op['operation_id'])
    assert state.owned('operations',op['operation_id'],'alice')['state']=='failed'
    assert (config.run_dir('run-one')/'core/snapshot.json').is_file()
    operations.process(op['operation_id'])
    assert state.owned('operations',op['operation_id'],'alice')['state']=='completed'
    assert service.get('/runs/run-one').json()['report']['checks']==original['checks']


def test_cross_folder_upload_dedup_and_active_overwrite(service,tmp_path):
    from cosmosforge.core.task_content import content_hash
    payload=tmp_path/'example'; payload.mkdir()
    for name in ['task.toml','instruction.md','environment/Dockerfile','solution/solve.sh','tests/test.sh']:
        f=payload/name; f.parent.mkdir(parents=True,exist_ok=True); f.write_text('')
    def upload(folder,**extra):
        stream=io.BytesIO()
        with tarfile.open(fileobj=stream,mode='w:gz') as tar: tar.add(payload,arcname='example')
        return service.post('/tasks',data={'folder':folder,**extra},files={'file':('example.tar.gz',stream.getvalue())})
    for folder in ['batch','second']:
        assert service.post('/folders',data={'name':folder}).status_code==200
        assert upload(folder).status_code==200
    a=config.task_dir('alice','batch/example')/'task/instruction.md'
    b=config.task_dir('alice','second/example')/'task/instruction.md'
    assert a.stat().st_ino==b.stat().st_ino
    old=content_hash(payload)
    run(task_id='batch/example',done=False)
    (payload/'instruction.md').write_text('new')
    assert upload('batch',conflict='write',expected_hash=old).status_code==409
    assert a.read_text()==b.read_text()==''


def test_pending_delete_fences_submission_and_upload(service):
    task()
    p=operations.plan('alice','task',['batch/task'])
    operations.execute('alice',p['plan_id'])
    with pytest.raises(Exception) as e:
        state.assert_available('alice',task_ids=['batch/task'])
    assert e.value.status_code==409


def test_parallel_reservations_cannot_exceed_quota(service):
    from concurrent.futures import ThreadPoolExecutor
    state.write(config.SERVER_ROOT/'storage-policy.json',{'quota_bytes':8192,'free_reserve_bytes':0})
    def take(i):
        try: usage.reserve('alice','upload-'+str(i),8192); return True
        except Exception as e:
            assert e.status_code==409
            return False
    with ThreadPoolExecutor(max_workers=4) as pool:
        assert sum(pool.map(take,range(4)))==1
    assert usage.summary('alice')['reserved_bytes']==8192


def test_partial_cancelled_rollout_retains_raw_reward(service):
    task(); run(done=False)
    from cosmosforge.server.queue.sqlite_queue import _connect
    with _connect() as db:
        db.execute("UPDATE jobs SET state='cancelled',finished_at=1 WHERE run_id='run-one'")
    op,_,_=delete(service,'run','run-one')
    assert op['state']=='completed',op
    manifest=service.get('/runs/run-one/core').json()
    raw=next(f for f in manifest['files'] if f['original_path'].endswith('result.json'))
    assert service.get('/runs/run-one/core/files/'+raw['id']).json()['verifier_result']['rewards']['reward']==1
    assert service.get('/runs/run-one').json()['state']=='cancelled'


def test_run_reservation_counts_before_queue_commit(service):
    state.write(config.SERVER_ROOT/'storage-policy.json',{'quota_bytes':8192,'free_reserve_bytes':0})
    usage.reserve('alice','run-provisional',8192)
    assert usage.summary('alice')['reserved_bytes']==8192
    with pytest.raises(Exception) as e: usage.reserve('alice','run-next',8192)
    assert e.value.status_code==409


def test_cached_storage_read_does_not_wait_for_owner_lock(service):
    from concurrent.futures import ThreadPoolExecutor
    task(); usage.summary('alice',refresh=True)
    ready=threading.Event(); release=threading.Event()
    def hold():
        with state.lock('alice'):
            ready.set(); release.wait(5)
    with ThreadPoolExecutor(max_workers=2) as pool:
        pool.submit(hold)
        assert ready.wait(1)
        try:
            result=pool.submit(usage.summary,'alice').result(timeout=1)
            assert result['quota_bytes']==100*1024**3
        finally: release.set()


def test_delete_preserves_fence_without_holding_owner_lock(service, monkeypatch):
    from concurrent.futures import ThreadPoolExecutor
    from threading import Event

    task()
    run()
    plan = operations.plan('alice', 'run', ['run-one'])
    op = operations.execute('alice', plan['plan_id'])
    entered, release = Event(), Event()
    real = operations.core.preserve

    def slow(owner, run_id):
        entered.set()
        assert release.wait(5)
        return real(owner, run_id)

    monkeypatch.setattr(operations.core, 'preserve', slow)
    with ThreadPoolExecutor(1) as pool:
        future = pool.submit(operations.process, op['operation_id'])
        try:
            assert entered.wait(3)
            with state.lock('alice', timeout=0):
                assert any(target['id'] == 'run-one' for target in state.pending_targets('alice'))
        finally:
            release.set()
        future.result(timeout=3)
    assert state.owned('operations', op['operation_id'], 'alice')['state'] == 'completed'
