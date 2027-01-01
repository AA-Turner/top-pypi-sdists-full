"""`xpander` command line: ship a new image to a container agent from CI or a terminal.

    xpander agent deploy AGENT_ID --image REGISTRY/REPO:TAG [--test-prompt TEXT [--expect TEXT]] [--stage-only]
    xpander agent versions AGENT_ID
    xpander agent rollback AGENT_ID --version N
    xpander agent auto-update AGENT_ID --on|--off [--test-prompt TEXT] [--expect TEXT]

Reads XPANDER_API_KEY (required) and XPANDER_API_URL (default https://api.xpander.ai; your own xpander's API on a
self-hosted install). Exit codes: 0 done, 1 refused or failed, 2 bad usage, 3 the test turn on the new image failed
(the live image was not changed).
"""

import argparse
import json
import os
import sys
from typing import Any, Dict, List, Optional, Tuple

import httpx

DEFAULT_API_URL = "https://api.xpander.ai"
# a deploy with a test waits for one full turn of the new image
DEPLOY_TIMEOUT_SECONDS = 600.0
READ_TIMEOUT_SECONDS = 60.0


class CliError(Exception):
    def __init__(self, message: str, code: int = 1, body: Any = None):
        super().__init__(message)
        self.code, self.body = code, body


def _api(args: argparse.Namespace) -> Tuple[str, Dict[str, str]]:
    key = os.environ.get("XPANDER_API_KEY") or ""
    if not key:
        raise CliError("XPANDER_API_KEY is not set. Create an API key in xpander (Settings -> API keys) and export it.", 2)
    base = (args.api_url or os.environ.get("XPANDER_API_URL") or DEFAULT_API_URL).rstrip("/")
    if not base.startswith(("https://", "http://localhost", "http://127.0.0.1")):
        raise CliError(f"XPANDER_API_URL must be an https URL, got {base!r}.", 2)
    return base, {"x-api-key": key, "content-type": "application/json", "user-agent": "xpander-cli"}


def _request(args: argparse.Namespace, method: str, path: str, body: Optional[Dict[str, Any]] = None, timeout: float = READ_TIMEOUT_SECONDS) -> Any:
    base, headers = _api(args)
    try:
        res = httpx.request(method, f"{base}/v1/agents/{args.agent_id}/container{path}", json=body, headers=headers, timeout=timeout)
    except httpx.HTTPError as e:
        raise CliError(f"Could not reach {base}: {type(e).__name__}: {e}")
    try:
        content = res.json() if res.content else None
    except ValueError:
        content = res.text
    if res.status_code >= 400:
        detail = content.get("detail") if isinstance(content, dict) else content
        if isinstance(detail, dict) and detail.get("error_code") == "test_failed":
            raise CliError(detail.get("message") or "The test turn failed.", 3, detail)
        message = detail.get("message") if isinstance(detail, dict) else detail
        raise CliError(f"{res.status_code}: {message or res.reason_phrase}", 1, content)
    return content


def _short(digest: Optional[str]) -> str:
    return (digest or "")[:19]


def _print(args: argparse.Namespace, data: Any, lines: List[str]) -> None:
    if args.json:
        print(json.dumps(data, indent=2))
    else:
        print("\n".join(lines))


def cmd_deploy(args: argparse.Namespace) -> int:
    image = {"image": args.image, **({"digest": args.digest} if args.digest else {})}
    if args.stage_only:
        staged = _request(args, "POST", "/candidate", image)
        _print(args, staged, [
            f"Staged {staged['image']} as version {staged['version']} ({_short(staged['digest'])}); live is still version {staged['live_version']}.",
            f"Try it: POST /v1/agents/{args.agent_id}/invoke?version={staged['version']}. Switch: xpander agent deploy {args.agent_id} --version {staged['version']} --digest {staged['digest']}",
        ])
        return 0
    body: Dict[str, Any] = {"version": args.version, **({"digest": args.digest} if args.digest else {})} if args.version else image
    if args.test_prompt:
        body["test"] = {"prompt": args.test_prompt, **({"expect": args.expect} if args.expect else {})}
    done = _request(args, "POST", "/deploy", body, timeout=DEPLOY_TIMEOUT_SECONDS)
    lines = [f"Live: {done.get('image')} @ {_short(done.get('digest'))} (version {done.get('version')}, was {done.get('previous_version')})."]
    if done.get("test"):
        lines.insert(0, f"Test turn passed on the new image (task {done['test'].get('task_id')}).")
    lines.append("Turns already running finish on the previous image.")
    _print(args, done, lines)
    return 0


def cmd_versions(args: argparse.Namespace) -> int:
    data = _request(args, "GET", f"/versions?limit={args.limit}")
    lines = []
    for v in data.get("versions") or []:
        mark = {"live": "* live  ", "staged": "  staged"}.get(v.get("state"), "        ")
        lines.append(f"{mark} v{v['version']:<5} {v.get('image') or v.get('url')}  {_short(v.get('digest'))}  {v.get('at') or ''}  {v.get('by') or ''}")
    _print(args, data, lines or ["No image versions yet."])
    return 0


def cmd_rollback(args: argparse.Namespace) -> int:
    done = _request(args, "POST", "/rollback", {"version": args.version}, timeout=DEPLOY_TIMEOUT_SECONDS)
    _print(args, done, [f"Rolled back to the image of version {args.version}: {done.get('image')} @ {_short(done.get('digest'))}, live as version {done.get('version')}."])
    return 0


def cmd_auto_update(args: argparse.Namespace) -> int:
    body: Dict[str, Any] = {"enabled": args.on}
    if args.test_prompt:
        body["test_prompt"] = args.test_prompt
    if args.expect:
        body["expect"] = args.expect
    state = _request(args, "PUT", "/auto-update", body)
    lines = [f"Auto-update is on: new digests of {state.get('tag')} are tested, then switched to for the agent owner."] if state.get("enabled") else ["Auto-update is off."]
    _print(args, state, lines)
    return 0


def parser() -> argparse.ArgumentParser:
    root = argparse.ArgumentParser(prog="xpander", description="xpander command line")
    root.add_argument("--api-url", help=f"xpander API base URL (default $XPANDER_API_URL or {DEFAULT_API_URL})")
    root.add_argument("--json", action="store_true", help="print the API's JSON answer")
    groups = root.add_subparsers(dest="group", required=True)
    agent = groups.add_parser("agent", help="container agents").add_subparsers(dest="command", required=True)

    deploy = agent.add_parser("deploy", help="pin, test and switch a container agent to a new image")
    deploy.add_argument("agent_id")
    target = deploy.add_mutually_exclusive_group(required=True)
    target.add_argument("--image", help="registry/repository:tag or registry/repository@sha256:<digest>; a tag is pinned to its digest now")
    target.add_argument("--version", type=int, help="switch to a version staged earlier with --stage-only")
    deploy.add_argument("--digest", help="with --image: pin this digest (sha256:<64 hex>); with --version: the digest you staged (refused if it changed)")
    deploy.add_argument("--test-prompt", help="send this to the new image as one turn first; the switch happens only if it completes")
    deploy.add_argument("--expect", help="with --test-prompt: the answer must contain this text (any case)")
    deploy.add_argument("--stage-only", action="store_true", help="pin and stage the image, do not switch")
    deploy.set_defaults(run=cmd_deploy)

    versions = agent.add_parser("versions", help="the images the agent ran, newest first")
    versions.add_argument("agent_id")
    versions.add_argument("--limit", type=int, default=30)
    versions.set_defaults(run=cmd_versions)

    rollback = agent.add_parser("rollback", help="make the image an older version ran live again")
    rollback.add_argument("agent_id")
    rollback.add_argument("--version", type=int, required=True)
    rollback.set_defaults(run=cmd_rollback)

    follow = agent.add_parser("auto-update", help="follow the image's tag: test and switch to each new digest")
    follow.add_argument("agent_id")
    turn = follow.add_mutually_exclusive_group(required=True)
    turn.add_argument("--on", dest="on", action="store_true")
    turn.add_argument("--off", dest="on", action="store_false")
    follow.add_argument("--test-prompt", help="the message of the test turn (default: Reply with the word ready.)")
    follow.add_argument("--expect", help="the test answer must contain this text (any case)")
    follow.set_defaults(run=cmd_auto_update)
    return root


def main(argv: Optional[List[str]] = None) -> int:
    args = parser().parse_args(argv)
    if getattr(args, "stage_only", False) and (args.version or args.test_prompt):
        print("--stage-only takes --image only.", file=sys.stderr)
        return 2
    # auto-update has a default test prompt, so --expect alone is fine there
    if getattr(args, "run", None) is cmd_deploy and args.expect and not args.test_prompt:
        print("--expect needs --test-prompt.", file=sys.stderr)
        return 2
    try:
        return args.run(args)
    except CliError as e:
        print(f"xpander: {e}", file=sys.stderr)
        if args.json and e.body is not None:
            print(json.dumps(e.body, indent=2), file=sys.stderr)
        elif e.code == 3 and isinstance(e.body, dict) and e.body.get("test"):
            print(f"test turn: status={e.body['test'].get('status')} result={str(e.body['test'].get('result'))[:500]}", file=sys.stderr)
        return e.code


if __name__ == "__main__":
    sys.exit(main())
