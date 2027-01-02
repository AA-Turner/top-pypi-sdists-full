"""A new desktop UI must work with a service that is still running the older API."""
from __future__ import annotations

import pytest

from browser_ui import click
from test_rewind_preview import conversation, message
from test_server import project as project_fixture
from test_web_workbench import start
import test_web_e2e as e2e

project = project_fixture
chrome_page = e2e.chrome_page


def finish(c, commit, *, journal=True):
    changes = c.snaps.diff(commit, max_chars=0)
    c.snaps.finish(commit, changes['to'])
    if journal:
        c.agent.journal('changes', files=changes['files'], commit=commit, to=changes['to'])
        c.mine()  # Fixture setup is not an external edit that should redraw the page during a click.


def old_service(page):
    # Only the new endpoint is absent. History, changes and rewind go through the real local test server.
    page.eval("window.compatFetch=fetch;window.previewRequests=[];fetch=(url,options)=>{"
              "previewRequests.push(String(url));return String(url).includes('/rewind-preview?') "
              "? Promise.resolve(new Response(JSON.stringify({error:'Not found.',code:'error'}),"
              "{status:404,headers:{'Content-Type':'application/json'}})) : compatFetch(url,options);}")


def open_rewind(page, n, *, blocked=False):
    page.wait_for(f"view.stream?.readyState === EventSource.OPEN && sessionReady === null "
                  f"&& document.querySelectorAll('.you .back').length > {n}")
    page.eval(f"(() => {{ const b = document.querySelectorAll('.you .back')[{n}]; "
              "b.dataset.compatRewind = 'selected'; b.scrollIntoView({block: 'center'}); b.focus(); })()")
    click(page, '[data-compat-rewind=selected]')
    page.wait_for("dialog.open && Boolean(dialog.querySelector('[name=revert-files]'))")
    click(page, '[name=revert-files]')
    if blocked:
        page.wait_for("Boolean(dialog.querySelector('.rewind-status button'))")
        assert page.eval("dialog.querySelector('.rewind-confirm').disabled")
    else:
        page.wait_for("Boolean(dialog.querySelector('.rewind-confirm:not(:disabled)'))")


@pytest.mark.parametrize('selected', [0, 1])
def test_old_service_previews_the_selected_checkpoint_and_rewinds_real_files(project, chrome_page, selected):
    c = conversation(project)
    first = message(c, 'First message')
    (c.cwd / 'first.txt').write_text('first\n')
    finish(c, first)
    second = message(c, 'Second message')
    (c.cwd / 'second.txt').write_text('second\n')
    finish(c, second)
    (c.cwd / 'personal.txt').write_text('not owned by the conversation\n')
    start(chrome_page, project, c.dir.name)
    old_service(chrome_page)
    open_rewind(chrome_page, selected, blocked=True)
    paths = chrome_page.eval("[...dialog.querySelectorAll('.rewind-file .file-name')].map(n=>n.textContent)")
    assert set(paths) == ({'first.txt', 'second.txt'} if selected == 0 else {'second.txt'})
    assert chrome_page.eval("dialog.querySelector('[name=revert-files]').checked && "
                            "!dialog.querySelector('[name=revert-files]').disabled")
    assert chrome_page.eval("previewRequests.some(path=>path.includes('/changes?commit='))")
    assert chrome_page.eval("dialog.textContent.includes('Restart the local service')")
    chrome_page.eval("dialog.querySelector('form').requestSubmit()")
    assert chrome_page.eval("dialog.open && !previewRequests.some(path=>path.endsWith('/rewind'))")
    assert (c.cwd / 'first.txt').read_text() == 'first\n' and (c.cwd / 'second.txt').read_text() == 'second\n'
    # Retry after the service is updated. Only a fresh preview can authorize a file restore.
    chrome_page.eval("fetch=compatFetch")
    click(chrome_page, '.rewind-status button')
    chrome_page.wait_for("!dialog.querySelector('.rewind-confirm').disabled")
    click(chrome_page, '.rewind-confirm')
    chrome_page.wait_for("!dialog.open && input.value.includes('message')")
    assert not (c.cwd / 'second.txt').exists()
    assert (c.cwd / 'first.txt').exists() == (selected == 1)
    assert (c.cwd / 'personal.txt').read_text() == 'not owned by the conversation\n'
    assert c.agent.meta['model_calls'] == 0 and not chrome_page.exceptions


def test_old_service_does_not_substitute_the_latest_checkpoint_for_an_unrecorded_earlier_one(project, chrome_page):
    c = conversation(project)
    first = message(c, 'First, no file changes')
    finish(c, first, journal=False)
    second = message(c, 'Second, changed files')
    (c.cwd / 'second.txt').write_text('second\n')
    finish(c, second)
    start(chrome_page, project, c.dir.name)
    old_service(chrome_page)
    open_rewind(chrome_page, 0, blocked=True)
    assert chrome_page.eval("dialog.querySelector('[name=revert-files]').checked && "
                            "!dialog.querySelector('[name=revert-files]').disabled")
    assert chrome_page.eval("dialog.textContent.includes('Restart the local service')")
    # The overview can refresh /changes in the background; only a chosen checkpoint belongs to this preview.
    assert chrome_page.eval("!dialog.querySelector('.rewind-file') && "
                            "!previewRequests.some(path=>path.includes('/changes?commit='))")
    click(chrome_page, '[name=revert-files]')
    click(chrome_page, '.rewind-confirm')
    chrome_page.wait_for("!dialog.open && input.value.includes('First')")
    assert (c.cwd / 'second.txt').read_text() == 'second\n'
    assert not chrome_page.exceptions


def test_old_service_no_changes_is_not_reported_as_a_preview_failure(project, chrome_page):
    c = conversation(project)
    commit = message(c, 'No changes')
    finish(c, commit, journal=False)
    start(chrome_page, project, c.dir.name)
    old_service(chrome_page)
    open_rewind(chrome_page, 0)
    assert chrome_page.eval("dialog.textContent.includes('No file changes to revert.')")
    assert chrome_page.eval("dialog.querySelector('[name=revert-files]').disabled")
    click(chrome_page, '.rewind-confirm')
    chrome_page.wait_for("!dialog.open && input.value === 'No changes'")
    assert not chrome_page.exceptions


def test_forced_rewind_asks_again_when_another_file_changed(project, chrome_page):
    c = conversation(project)
    commit = message(c, 'Create both files')
    a, b = c.cwd / 'a.txt', c.cwd / 'b.txt'
    a.write_text('one')
    b.write_text('two')
    finish(c, commit)
    a.write_text('my edit')
    start(chrome_page, project, c.dir.name)
    open_rewind(chrome_page, 0)
    assert chrome_page.eval("dialog.querySelector('.rewind-status').textContent.startsWith('1 file ')")
    b.write_text('my later edit')
    click(chrome_page, '.rewind-confirm')
    chrome_page.wait_for("dialog.open && dialog.querySelector('.rewind-status')?.textContent.startsWith('2 files ')")
    assert a.read_text() == 'my edit' and b.read_text() == 'my later edit'
    click(chrome_page, '.rewind-confirm')
    chrome_page.wait_for("!dialog.open && input.value === 'Create both files'")
    assert not a.exists() and not b.exists() and not chrome_page.exceptions


@pytest.mark.parametrize('unavailable', ['error', 'unversioned', 'legacy'])
def test_unverified_preview_never_submits_a_file_rewind(project, chrome_page, unavailable):
    page = chrome_page
    c = conversation(project)
    first = message(c, 'First')
    (c.cwd / 'first.txt').write_text('one')
    finish(c, first)
    start(page, project, c.dir.name)
    if unavailable == 'legacy':
        old_service(page)
    elif unavailable == 'error':
        page.eval("window.send=fetch;fetch=(url,opts)=>String(url).includes('/rewind-preview?') "
                  "? Promise.resolve(new Response(JSON.stringify({error:'Try later'}),{status:503})) : send(url,opts)")
    else:
        page.eval("window.send=fetch;fetch=async(url,opts)=>{const response=await send(url,opts);"
                  "if(!String(url).includes('/rewind-preview?'))return response;"
                  "const data=await response.json();delete data.revision;return Response.json(data)}")
    page.eval("window.savedFetch=fetch;window.rewinds=[];fetch=(url,opts)=>{"
              "if(String(url).endsWith('/rewind')) rewinds.push(JSON.parse(opts.body).what);"
              "return savedFetch(url,opts)}")
    open_rewind(page, 0, blocked=True)
    second = message(c, 'Second')
    (c.cwd / 'later.txt').write_text('two')
    finish(c, second)
    page.eval("dialog.querySelector('form').requestSubmit()")
    assert page.eval("dialog.open && !rewinds.length")
    assert len(c.asked()) == 2
    click(page, '[name=revert-files]')
    click(page, '[name=revert-files]')
    assert page.eval("dialog.querySelector('.rewind-confirm').disabled")
    click(page, '[name=revert-files]')
    click(page, '.rewind-confirm')
    page.wait_for("!dialog.open && input.value === 'First'")
    assert page.eval('rewinds') == ['conversation']
    assert (c.cwd / 'first.txt').read_text() == 'one' and (c.cwd / 'later.txt').read_text() == 'two'
    assert not c.asked() and not page.exceptions
