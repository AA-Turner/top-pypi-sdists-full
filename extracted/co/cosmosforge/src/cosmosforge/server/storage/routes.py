"""Authenticated storage API; blocking work runs in the thread pool."""
from pathlib import Path
from typing import Literal
from fastapi import APIRouter, Header, Query
from fastapi.responses import JSONResponse, FileResponse
from pydantic import BaseModel, Field
from cosmosforge import config
from . import maintenance, operations, state, usage

router = APIRouter()


def owner(token):
    from cosmosforge.server.api import _auth
    return _auth(token)


class PlanRequest(BaseModel):
    kind: Literal['run', 'task', 'folder']
    ids: list[str] = Field(min_length=1, max_length=100)
    cascade: bool = False
    mode: Literal['retain_core'] = 'retain_core'


class ExecuteRequest(BaseModel):
    plan_id: str


@router.get('/storage')
def storage(x_token: str = Header(default=''), refresh: bool = False):
    return usage.summary(owner(x_token), refresh=refresh)


@router.get('/storage/resources')
def resources(kind: Literal['run','task','folder']='task', cursor: int=Query(0,ge=0),
              limit: int=Query(50,ge=1,le=100), x_token: str=Header(default='')):
    from cosmosforge.server import store
    user=owner(x_token)
    ids = ([r for r, _ in store.owner_runs(user)] if kind=='run' else
           sorted(store.list_tasks(user)) if kind=='task' else sorted(f for f in store.list_folders(user) if f!='default'))
    rows=[]
    for ident in ids[cursor:cursor+limit]:
        t=operations.resource(user,kind,ident,True)
        size,logical=usage.allocated(map(Path, t['paths']))
        rows.append({'id':ident,'kind':kind,'allocated_bytes':size,'logical_bytes':logical,
                     'active':bool(state.active(user, **operations.job_filter(t)))})
    return {'items':rows,'next_cursor':cursor+limit if cursor+limit<len(ids) else None}


@router.post('/storage/deletion-plans')
def preview(body: PlanRequest, x_token: str=Header(default='')):
    return operations.plan(owner(x_token),body.kind,body.ids,body.cascade)


def accepted(user, plan_id, key, expected=None):
    result=operations.execute(user,plan_id,key,expected)
    maintenance.notify()
    return JSONResponse(result,status_code=202,headers={'Location':'/storage/operations/'+result['operation_id']})


@router.post('/storage/deletions')
def execute(body: ExecuteRequest, x_token: str=Header(default=''), idempotency_key: str|None=Header(default=None)):
    return accepted(owner(x_token),body.plan_id,idempotency_key)


@router.delete('/runs/{run_id}')
def delete_run(run_id: str, plan_id: str, x_token: str=Header(default=''), idempotency_key: str|None=Header(default=None)):
    return accepted(owner(x_token),plan_id,idempotency_key,('run',run_id))


@router.delete('/folders/{folder}/tasks/{name}')
def delete_task(folder: str,name: str,plan_id: str,x_token: str=Header(default=''),idempotency_key: str|None=Header(default=None)):
    return accepted(owner(x_token),plan_id,idempotency_key,('task',folder+'/'+name))


@router.delete('/tasks/{task_id}')
def delete_legacy(task_id: str,plan_id: str,x_token: str=Header(default=''),idempotency_key: str|None=Header(default=None)):
    return accepted(owner(x_token),plan_id,idempotency_key,('task',task_id))


@router.delete('/folders/{folder}')
def delete_folder(folder: str,plan_id: str,cascade: bool=False,x_token: str=Header(default=''),idempotency_key: str|None=Header(default=None)):
    user=owner(x_token); p=state.owned('plans',plan_id,user)
    if any(t['cascade'] != cascade for t in p['targets']): state.fail('plan_mismatch','Cascade must match preview')
    return accepted(user,plan_id,idempotency_key,('folder',folder))


@router.get('/storage/operations/{operation_id}')
def operation(operation_id: str,x_token: str=Header(default='')):
    return operations.public(state.owned('operations',operation_id,owner(x_token)))


@router.post('/storage/operations/{operation_id}/retry')
def retry(operation_id: str,x_token: str=Header(default='')):
    user=owner(x_token)
    with state.lock(user):
        op=state.owned('operations',operation_id,user)
        if op['state']=='failed':
            op['state']='pending'; state.write(state.record('operations',operation_id),op)
    maintenance.notify()
    return JSONResponse(operations.public(op),status_code=202)


@router.get('/runs/{run_id}/core')
def core_manifest(run_id: str,x_token: str=Header(default='')):
    from cosmosforge.server.views.run_views import owned_run_meta
    owned_run_meta(owner(x_token),run_id)
    result=state.read(config.run_dir(run_id)/'core/manifest.json')
    if not result: state.fail('not_found','Core archive is not available',404)
    return result


@router.get('/runs/{run_id}/core/files/{file_id}')
def core_file(run_id: str,file_id: str,x_token: str=Header(default='')):
    manifest=core_manifest(run_id,x_token)
    entry=next((e for e in manifest['files'] if e['id']==file_id),None)
    if not entry: state.fail('not_found','Core evidence not found',404)
    return FileResponse(config.run_dir(run_id)/'core'/entry['stored_path'])
