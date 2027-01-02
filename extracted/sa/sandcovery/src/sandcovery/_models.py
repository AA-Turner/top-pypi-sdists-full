from __future__ import annotations

from collections.abc import Sequence
from typing import Annotated, Any, Generic, Literal, NamedTuple, NotRequired, TypeVar

from pydantic import BaseModel, ConfigDict, Field, StrictBool, StrictInt, StrictStr
from typing_extensions import TypedDict

from ._machines import Machine
from ._types import AnyTextFromJson, UtcTimestamp


class _Model(BaseModel):
    model_config = ConfigDict(frozen=True, defer_build=True, hide_input_in_errors=True)


ACTIVITY_ACTIONS = ("sandbox.create", "sandbox.create_attempt", "sandbox.destroy", "sandbox.exec", "sandbox.exec_detached", "sandbox.expire", "sandbox.extend", "sandbox.pause", "sandbox.resume", "sandbox.snapshot",)
CI_JOB_CONCLUSIONS = ("action_required", "cancelled", "failure", "neutral", "skipped", "success", "timed_out",)
DATA_LOCATIONS = ("AD", "AE", "AF", "AG", "AI", "AL", "AM", "AO", "AQ", "AR", "AS", "AT", "AU", "AW", "AX", "AZ", "BA", "BB", "BD", "BE", "BF", "BG", "BH", "BI", "BJ", "BL", "BM", "BN", "BO", "BQ", "BR", "BS", "BT", "BV", "BW", "BY", "BZ", "CA", "CC", "CD", "CF", "CG", "CH", "CI", "CK", "CL", "CM", "CN", "CO", "CR", "CU", "CV", "CW", "CX", "CY", "CZ", "DE", "DJ", "DK", "DM", "DO", "DZ", "EC", "EE", "EG", "EH", "ER", "ES", "ET", "FI", "FJ", "FK", "FM", "FO", "FR", "GA", "GB", "GD", "GE", "GF", "GG", "GH", "GI", "GL", "GM", "GN", "GP", "GQ", "GR", "GS", "GT", "GU", "GW", "GY", "HK", "HM", "HN", "HR", "HT", "HU", "ID", "IE", "IL", "IM", "IN", "IO", "IQ", "IR", "IS", "IT", "JE", "JM", "JO", "JP", "KE", "KG", "KH", "KI", "KM", "KN", "KP", "KR", "KW", "KY", "KZ", "LA", "LB", "LC", "LI", "LK", "LR", "LS", "LT", "LU", "LV", "LY", "MA", "MC", "MD", "ME", "MF", "MG", "MH", "MK", "ML", "MM", "MN", "MO", "MP", "MQ", "MR", "MS", "MT", "MU", "MV", "MW", "MX", "MY", "MZ", "NA", "NC", "NE", "NF", "NG", "NI", "NL", "NO", "NP", "NR", "NU", "NZ", "OM", "PA", "PE", "PF", "PG", "PH", "PK", "PL", "PM", "PN", "PR", "PS", "PT", "PW", "PY", "QA", "RE", "RO", "RS", "RU", "RW", "SA", "SB", "SC", "SD", "SE", "SG", "SH", "SI", "SJ", "SK", "SL", "SM", "SN", "SO", "SR", "SS", "ST", "SV", "SX", "SY", "SZ", "TC", "TD", "TF", "TG", "TH", "TJ", "TK", "TL", "TM", "TN", "TO", "TR", "TT", "TV", "TW", "TZ", "UA", "UG", "UM", "US", "UY", "UZ", "VA", "VC", "VE", "VG", "VI", "VN", "VU", "WF", "WS", "XK", "YE", "YT", "ZA", "ZM", "ZW", "EU", "Global", "Customer",)
EGRESS_MODES = ("allow_all", "allowlist", "deny_all",)
GPU_TYPES = ("a10", "a100-40gb", "a100-80gb", "a10g", "a30", "a40", "b200", "b300", "gaudi2", "gh200", "h100", "h200", "l4", "l40", "l40s", "mi300x", "mi325x", "mi355x", "rtx-3090", "rtx-4000-ada", "rtx-4000-sff-ada", "rtx-4060", "rtx-4090", "rtx-5090", "rtx-6000-ada", "rtx-a4000", "rtx-a5000", "rtx-a6000", "rtx-pro-6000", "t4", "v100",)
OPERATING_SYSTEMS = ("linux", "windows", "macos",)
PROVIDERS = ("ab0t", "abyss", "acomputermadeofpages", "acs", "aerolvm", "agend", "agent37", "agent37vm", "agental", "agentboxes", "agentboxru", "agentboxvojtabiberle", "agentcagepnnl", "agentcomp", "agentcube", "agenticcloudcomputer", "agenticsandboxes", "agentlaunchxonovex", "agentos", "agentplaza", "agentrunbox", "agentrunsinack", "agentsafehouse", "agentsandboxjeremyhiggs", "agentsandboxmarvincaspar", "agentsandboxvivek1504", "agentsandboxvm", "agentshieldritualdev", "agentspace", "agentvmsylvinus", "agnt", "ags", "agysandbox", "ahvmagenthouse", "aiagentsandboxjanvojt", "aicage", "ailoy", "aiosandbox", "airgap", "airlock", "airlockai", "airlockbysorrelsystems", "aisandbox", "aisisandboxing", "akernel", "alcless", "alibaba", "aliensandbox", "allium", "almostnode", "amika", "anona", "apify", "applecontainer", "aquanode", "arcbox", "archil", "arrakis", "arrakisgoodailabs", "asb", "assistantsandbox", "augur", "autogradersandbox", "autoresearch", "aws", "awsruntime", "ax", "axern", "axp", "azure", "azuresandboxes", "azurevm", "bandsox", "baseten", "bashkit", "bastion", "bead", "beam", "beeuni", "bitrise", "blaxel", "blinknew", "blockrun", "bluebag", "boat", "bonya", "bottlefire", "bouvet", "boxcompute", "boxd", "boxed", "boxesdev", "boxfab", "boxline", "boxlite", "boxpi", "boxquell", "boxsh", "branchvm", "brimble", "briq", "briqyard", "bruny", "bsdkrun", "bubblejail", "bubblesandbox", "bubblewrapclaude", "buddy", "bunkervm", "burner", "bxmac", "byggflow", "cage", "cageforge", "cantainer", "cantelop", "canter", "capsem", "capsulate", "carrowday", "casecomputer", "cathedral", "cco", "celesto", "cella", "chalk", "clampdown", "claudecagezbateson", "claudevmshudza", "clawstainer", "cleat", "closedbox", "cloudflare", "cloudflarecomputer", "cloudish", "cloudrun", "clousd", "cocoon", "codelima", "codesandbox", "codesandboxmcp", "codespaces", "codewire", "codexcontainer", "coi", "computesdk", "concave", "condensation", "controlplane", "convergence", "convoxsandboxes", "coop", "corevelos", "covearnavprabhu", "covetmc", "cplt", "createos", "cryo", "csb", "cssandbox", "cubicle", "cuse", "cuti", "cyqle", "datalayer", "daytona", "daytonamacos", "daytonav2", "daytonawindows", "dedalus", "deepcove", "deepinfra", "deltaboxlite", "depot", "deutschecloudcodesandboxes", "devboxfoobarto", "devcell", "devly", "devsandbox", "dextosandboxes", "differently", "digitalocean", "digitaloceanmicrovms", "dinery", "dory", "droneshipsandboxes", "durative", "dvmrun", "e2b", "eased", "easybitssandboxes", "ec2", "ec2mac", "eclipseenclave", "edgebox", "edshell", "enclo", "engine", "ent", "envrl", "epochaltimeportalsandbox", "eryx", "esnccompute", "eurobasesandboxes", "everstacksandboxes", "exe", "execsandbox", "exxec", "ezjail", "fcvmejc3", "fibre", "figaro", "firebox", "firecrab", "firecrawl", "firejail", "flame", "flashbox", "flatpak", "fleet", "fleetfleetflisksi", "flujo", "fly", "flyperformance", "fragfalcon", "freebsdjails", "freestyle", "gcpu", "genspark", "getrolloutsdev", "ghostpantalk", "gitterm", "gitvm", "gke", "glaipnir", "glasshouse", "glovebox", "gmi", "goairix", "gocracker", "goldvmmanager", "gomicrovm", "goodpotato", "google", "gr8", "greywall", "groundboxsandboxes", "guestsandbox", "guino", "guplet", "gvx", "h5i", "handler", "hangarhangarbot", "hangarusehangarai", "hatch", "heaven", "helix", "hermetarium", "heyo", "hisn", "hivebox", "hivebycerra", "hiver", "hobo", "homemade", "hops", "hostel", "hotcell", "hotdesk", "hpcsandbox", "huggingface", "hullworksandboxplatform", "husker", "hutch", "hypeman", "hyper", "hyperbrowser", "hyperlightsandbox", "imp", "infercrane", "inngest", "instabox", "instavm", "interpretertools", "ipybox", "ironcurtain", "island", "isobox", "isol8", "izba", "justbash", "justrun", "k7", "kedge", "keln", "kern", "kernel", "kernelbox", "kiln", "kilntainers", "koala", "kombusemicrovm", "kosa8", "koyeb", "krunvm", "kubernetes", "kumabox", "kyoravms", "lambda", "landrun", "langsmith", "lazaret", "leash", "lens", "librechat", "libresbx", "lifo", "lilbox", "limrun", "lingcage", "linuxplease", "lithops", "litterbox", "littlebigbrainsandboxes", "loaner", "locki", "loopsandbox", "lumicage", "lyngvi", "machine0", "macswarm", "mandala", "manyoyo", "maritime", "mcpconsoleposit", "mcprunner", "mcpservercodeexecutionmode", "membrane", "microsandbox", "microvm", "microvmnix", "minijail", "minimal", "minitapmachines", "mino", "miosa", "mobilenext", "mobilerun", "modal", "molted", "monkeybox", "morph", "morphdevbox", "mosaic", "mostlyrightdatasandboxes", "muapisandboxapi", "muvm", "mvmtinylabscom", "mxc", "naive", "nakedbox", "namespace", "namespacedevbox", "namespacemacos", "namespacewindows", "nanosandboxerioharrison", "nanosandboxnanosandboxai", "navaris", "nebius", "needy", "nerdbox", "nexengine", "nexusbox", "nirvana", "nitro", "nixcage", "nixpak", "nixvm", "nixwrap", "nodus", "nomac", "northflank", "novita", "nsjail", "nvx", "oaispterrarium", "oblien", "offbox", "offrig", "offstage", "okteto", "omnibridge", "omnirun", "onctl", "onlyboxes", "onyxpythonsandbox", "openclawmachines", "opencodebox", "opencodesandbox", "opendesktop", "openhands", "openrelaysandboxes", "openreward", "opensandboxlabs", "openscale", "openshell", "orble", "orcabot", "orgo", "orgowindows", "oring", "orkestr", "ovrin", "paddock", "paddockbaierjan", "pandastack", "pandora", "paperplanes", "pcplace", "pctxsandbox", "phron", "picobox", "pilldrops", "pinecomputer", "piston", "platinum", "pocketenv", "pollinationssandboxes", "polsso", "polyaxonmloperator", "prime", "prized", "projectsandbox", "promigence", "purgatoriump9m", "pveagents", "pybox", "pysandboxes", "pythonsandboxzjwan461", "qiniu", "qovery", "quave", "qubesos", "quietrobotsandboxes", "quivvo", "railway", "ramus", "rarecloudaisandboxes", "raytrace", "reef", "regent", "render", "revyl", "rooagiagentsupervisor", "runcloud", "runjail", "runnercodes", "runta", "runtime", "rustsandboxrsb", "sail", "sand", "sandbase", "sandboxa", "sandboxagent", "sandboxai", "sandboxaic0decave", "sandboxapi", "sandboxasaservice", "sandboxayush6624", "sandboxbwrapnix", "sandboxdteleport", "sandboxdthintake", "sandboxfleet", "sandboxfusion", "sandboxio", "sandboxplease", "sandboxrouting", "sandboxrun", "sandcat", "sandnix", "sandscale", "sandstorm", "sandvault", "sandwine", "sandy", "sbxslok", "scalix", "screenbox", "scuro", "secondbox", "secureexec", "server4agent", "shardflux", "sharkmagic", "sheena", "shuru", "sicagentsandbox", "signadot", "siliconsandbox", "silo", "simular", "siwithin", "skeld", "skypilotcodesandbox", "smolvm", "solari", "soma", "spens", "spheron", "sprites", "spuntosandbox", "srt", "stackshiftcomputers", "stacyvm", "stereos", "strandsbox", "strandsshell", "stratabox", "sufy", "supermachine", "superserve", "swerex", "syntix", "sysbox", "systemdnspawn", "tarkacodesandboxes", "tartaros", "tartyolo", "teenytiny", "tego", "temps", "tenelis", "tenki", "tensorlake", "terminalmac", "tesser", "testmuembody", "thevibehosting", "tiny", "tonka", "torkbotsandbox", "toshisandbox", "tracefuse", "trapezium", "trustedremoteexecutionrex", "tsk", "tuistsandboxes", "tupper", "twin", "ucloud", "uncontainer", "unikraft", "uno", "upstash", "vajra", "vercel", "vers", "vibe", "vibebox", "vibekit", "vibemon", "virtax", "visor", "vmchamp", "vmlab", "vmyard", "volcanosandboxes", "vyoma", "watasu", "wbx", "workbox", "wrapvm", "yolobox", "yolojail", "zddy", "zelcage", "zerops", "zipbox", "zode",)
REGIONS = ("asia", "eu", "sa", "us",)
SLUGS = ("sandcovery/2x4", "sandcovery/2x4:cheapest", "sandcovery/nx16:cheapest", "sandcovery/2xn:fastest", "sandcovery/nxn:most-reliable", "boat/2x4", "e2b/2x0.5", "boat", "sandcovery", "sandcovery/rtx5090", "modal/2xh100",)
STANDARD_SIZES = ("1x2", "2x4", "4x8", "8x16",)
RETRY_SECONDS = (0.25, 1, 2, 5,)


ATTACH_PROTOCOL = "sandcovery-attach-v1"
CAPY_AUDIENCE_PREFIX = "https://www.sandcovery.com/orgs/"
CAPY_KEYS_PATH = "/api/v1/capy/keys"
CHECK_SECONDS = 15
CHUNK_BYTES = 65536
CLOSE_SECONDS = 10
FETCH_LIMIT_SECONDS = 300
LATE_CREATE_SECONDS = 86700
MAX_ARCHIVE_BYTES = 104857600
MAX_ARCHIVE_MEMBERS = 100000
MAX_ARCHIVE_MIB = 100
MAX_EXPANDED_BYTES = 1073741824
MAX_EXPANDED_GIB = 1
MAX_PAGE_LIMIT = 100
ORIGIN_DIGEST_CHARACTERS = 16
REPLACED_CLOSE_CODE = 4000
SANDCOVERY_ORIGIN = "https://www.sandcovery.com"
SDK_AGENT_PREFIX = "sandcovery-sdk-"
STDERR = 2
STDIN = 0
STDOUT = 1
STREAM_FAILURE_EVENT = "effect/http-api/stream/failure"
TICKET_PROTOCOL_PREFIX = "sandcovery-ticket."
TOOL_INTENT_HEADER = "tool-intent"
UNACKNOWLEDGED_LIMIT_BYTES = 8388608
UNOPENED_SECONDS = 25
UPLOAD_BODY_MAX_BYTES = 104857600
UPLOAD_PARTS_AT_ONCE = 4
WEBHOOK_SIGNATURE_HEADER = "sandcovery-webhook-signature"
WEBHOOK_SIGNATURE_PREFIX = "sha256="


HackathonSlugPath = Annotated[StrictStr, Field(min_length=1, pattern="^[a-z0-9-]+$")]
ShareTokenPath = Annotated[StrictStr, Field(min_length=43, max_length=43, pattern="^([0-9a-zA-Z-_]{4})*(([0-9a-zA-Z-_]{2}(==)?)|([0-9a-zA-Z-_]{3}(=)?))?$")]


class AccountLimit(_Model):
    detail: Annotated[str, Field(min_length=1)]
    source_url: Annotated[str, Field(min_length=1)]


class AccountlessTrial(_Model):
    api_key: str
    claim_url: str
    expires_at: UtcTimestamp
    organization_id: Annotated[str, Field(min_length=1)]


class ActivityEventFailed(_Model):
    action: ActivityAction
    api_key_id: str | None
    at: UtcTimestamp
    error: str
    id: Annotated[str, Field(min_length=1)]
    outcome: Literal["failed"]
    provider: Provider | None
    sandbox_id: str | None


class ActivityEventSucceeded(_Model):
    action: ActivityAction
    api_key_id: str | None
    at: UtcTimestamp
    error: None
    id: Annotated[str, Field(min_length=1)]
    outcome: Literal["succeeded"]
    provider: Provider | None
    sandbox_id: str | None


class ActivityList(_Model):
    data: list[ActivityEvent]
    next_cursor: str | None


class ActivitySummary(_Model):
    failed_creates: Annotated[StrictInt, Field(ge=0, le=9007199254740991)]
    providers: list[ActivitySummaryProvidersItem]


class ActivitySummaryProvidersItem(_Model):
    attempts: Annotated[StrictInt, Field(ge=0, le=9007199254740991)]
    failed: Annotated[StrictInt, Field(ge=0, le=9007199254740991)]
    succeeded: Annotated[StrictInt, Field(ge=0, le=9007199254740991)]
    days: list[ActivitySummaryProvidersItemDaysItem]
    provider: Provider


class ActivitySummaryProvidersItemDaysItem(_Model):
    attempts: Annotated[StrictInt, Field(ge=0, le=9007199254740991)]
    failed: Annotated[StrictInt, Field(ge=0, le=9007199254740991)]
    succeeded: Annotated[StrictInt, Field(ge=0, le=9007199254740991)]
    day: str


class Agent(_Model):
    created_at: UtcTimestamp
    hosted: StrictBool
    files_from: UtcTimestamp | None = None
    files_rescued: StrictBool | None = None
    id: str
    last_box_lost: StrictBool | None = None
    last_error: str | None
    preset: Annotated[str, Field(min_length=1)]
    renewed_at: UtcTimestamp | None
    routing: AgentRouting
    sandbox_expires_at: UtcTimestamp | None
    sandbox_id: str | None
    stage: AgentStage | str | None
    status: AgentStatus | str
    updated_at: UtcTimestamp


class AgentList(_Model):
    data: list[Agent]


class AgentLogs(_Model):
    log: str
    sandbox_id: str


class AgentNativeSetup(_Model):
    browser: StrictBool
    guide: Annotated[str, Field(min_length=1)]
    terminal: Annotated[str, Field(min_length=1)] | None


class AgentPreset(_Model):
    icon: Annotated[str, Field(min_length=1)]
    id: Annotated[str, Field(min_length=1)]
    license: Annotated[str, Field(min_length=1)]
    memory_mib: Annotated[StrictInt, Field(ge=-9007199254740991, le=9007199254740991)]
    name: Annotated[str, Field(min_length=1)]
    repository: Annotated[str, Field(min_length=1)]
    setup: AgentNativeSetup
    subtitle: Annotated[str, Field(min_length=1)]
    summary: Annotated[str, Field(min_length=1)]
    version: Annotated[str, Field(min_length=1)]
    web: AgentWebApp | None


class AgentPresetList(_Model):
    data: list[AgentPreset]


class AgentRouting(_Model):
    disk_mib: Annotated[StrictInt, Field(ge=1024, le=9007199254740991)] | None = None
    provider: ProviderPreferences | None = None
    region: Region | None = None
    slug: Slug | None = None
    slugs: Annotated[list[Slug], Field(min_length=1, max_length=8)] | None = None


class AgentRoutingDict(TypedDict, closed=True):
    disk_mib: NotRequired[Annotated[StrictInt, Field(ge=1024, le=9007199254740991)] | None]
    provider: NotRequired[ProviderPreferencesDict | None]
    region: NotRequired[Region | None]
    slug: NotRequired[Slug | Machine | None]
    slugs: NotRequired[Annotated[Sequence[Slug | Machine], Field(min_length=1, max_length=8)] | None]


class AgentSessionRequest(_Model):
    cols: Annotated[StrictInt, Field(ge=1, le=65535)]
    rows: Annotated[StrictInt, Field(ge=1, le=65535)]


class AgentSessionRequestDict(TypedDict, closed=True):
    cols: Annotated[StrictInt, Field(ge=1, le=65535)]
    rows: Annotated[StrictInt, Field(ge=1, le=65535)]


class AgentSetup(_Model):
    choices: list[AgentSetupChoice]
    ended: StrictBool
    set_up: StrictBool
    steps: list[AgentSetupStep]
    typing: StrictBool


class AgentSetupChoice(_Model):
    label: str
    selected: StrictBool


class AgentSetupRequest(_Model):
    choice: Annotated[StrictInt, Field(ge=0, le=9007199254740991)] | None
    start_over: StrictBool
    text: Annotated[str, Field(max_length=4096)] | None = None


class AgentSetupRequestDict(TypedDict, closed=True):
    choice: Annotated[StrictInt, Field(ge=0, le=9007199254740991)] | None
    start_over: StrictBool
    text: NotRequired[Annotated[str, Field(max_length=4096)]]


class AgentSetupRequestOptionsDict(TypedDict, closed=True):
    text: NotRequired[Annotated[str, Field(max_length=4096)]]


class AgentSetupStep(_Model):
    kind: Literal["done", "working", "question", "note", "warning", "error"] | str
    lines: list[str]
    title: str


class AgentSshRequest(_Model):
    public_key: Annotated[str, Field(min_length=1, max_length=16384)]


class AgentSshRequestDict(TypedDict, closed=True):
    public_key: Annotated[str, Field(min_length=1, max_length=16384)]


class AgentWebApp(_Model):
    path: str
    port: Annotated[StrictInt, Field(ge=0, le=9007199254740991)]
    preview: StrictBool
    setup: StrictBool


class AgentWebLink(_Model):
    preview: AgentWebPreview | None
    url: Annotated[str, Field(min_length=1)]


class AgentWebPreview(_Model):
    expires_at: UtcTimestamp | None
    url: Annotated[str, Field(min_length=1)]


class AgentWebSignInRequest(_Model):
    host: Annotated[str, Field(min_length=1, max_length=253)] | None = None
    state: Annotated[str, Field(min_length=1, max_length=256)]


class AgentWebSignInRequestDict(TypedDict, closed=True):
    host: NotRequired[Annotated[str, Field(min_length=1, max_length=253)]]
    state: Annotated[str, Field(min_length=1, max_length=256)]


class AgentWebSignInRequestOptionsDict(TypedDict, closed=True):
    host: NotRequired[Annotated[str, Field(min_length=1, max_length=253)]]


class AlertSettings(_Model):
    cpu_percent: Annotated[StrictInt, Field(ge=1, le=100)] | None
    memory_percent: Annotated[StrictInt, Field(ge=1, le=100)] | None
    sustained_minutes: Annotated[StrictInt, Field(ge=1, le=60)]


class AmbassadorClaimRequest(_Model):
    code: Annotated[str, Field(min_length=1, max_length=64)] | None = None
    membership_id: Annotated[str, Field(min_length=1, max_length=200)]
    program: AmbassadorProgram_1
    proof_url: Annotated[str, Field(min_length=1, max_length=500)] | None = None


class AmbassadorClaimRequestDict(TypedDict, closed=True):
    code: NotRequired[Annotated[str, Field(min_length=1, max_length=64)]]
    membership_id: Annotated[str, Field(min_length=1, max_length=200)]
    program: AmbassadorProgram_1
    proof_url: NotRequired[Annotated[str, Field(min_length=1, max_length=500)]]


class AmbassadorClaimRequestOptionsDict(TypedDict, closed=True):
    code: NotRequired[Annotated[str, Field(min_length=1, max_length=64)]]
    proof_url: NotRequired[Annotated[str, Field(min_length=1, max_length=500)]]


class AmbassadorGrant(_Model):
    applied_at: UtcTimestamp
    code: Annotated[str, Field(min_length=1)] | None
    expires_at: UtcTimestamp | None
    granted_at: UtcTimestamp | None
    membership_id: Annotated[str, Field(min_length=1)]
    program: AmbassadorProgram | str
    proof_type: AmbassadorProofType | str
    proof_url: Annotated[str, Field(min_length=1)] | None
    recheck_at: UtcTimestamp | None
    status: AmbassadorStatus | str


class AmbassadorState(_Model):
    ambassador: AmbassadorGrant | None
    waitlist: AmbassadorWaitlist | None = None


class AmbassadorWaitlist(_Model):
    place: Annotated[StrictInt, Field(ge=0, le=9007199254740991)]
    referral_url: Annotated[str, Field(min_length=1)]
    referrals: Annotated[StrictInt, Field(ge=0, le=9007199254740991)]


class AnonymousLeaderboardEntry(_Model):
    vcpu_seconds: Annotated[StrictInt, Field(ge=0, le=9007199254740991)]
    watt_hours: Annotated[float, Field(ge=0)]


class AttachTicket(_Model):
    expires_at: UtcTimestamp
    relay_id: str
    ticket: str
    url: str | None = None


class AutoTopUp(_Model):
    amount_micro_usd: Annotated[StrictInt, Field(ge=0, le=9007199254740991)] | None
    enabled: StrictBool
    failed_at: UtcTimestamp | None
    failure: str | None
    limit: AutoTopUpLimit | None = None
    limited_until: UtcTimestamp | None = None
    threshold_micro_usd: Annotated[StrictInt, Field(ge=0, le=9007199254740991)] | None


class AutoTopUpChange(_Model):
    auto_top_up: AutoTopUp
    url: str | None


class AutoTopUpLimitAmount(_Model):
    interval: Annotated[Literal["hour", "day", "week", "month"] | str, AnyTextFromJson()]
    kind: Literal["amount"]
    max_charged_micro_usd: Annotated[StrictInt, Field(ge=1000000, le=9007199254740991)]


class AutoTopUpLimitAmountDict(TypedDict, closed=True):
    interval: Literal["hour", "day", "week", "month"]
    kind: Literal["amount"]
    max_charged_micro_usd: Annotated[StrictInt, Field(ge=1000000, le=9007199254740991)]


class AutoTopUpLimitCount(_Model):
    interval: Annotated[Literal["hour", "day", "week", "month"] | str, AnyTextFromJson()]
    kind: Literal["count"]
    max_top_ups: Annotated[StrictInt, Field(ge=1, le=9007199254740991)]


class AutoTopUpLimitCountDict(TypedDict, closed=True):
    interval: Literal["hour", "day", "week", "month"]
    kind: Literal["count"]
    max_top_ups: Annotated[StrictInt, Field(ge=1, le=9007199254740991)]


class AutoTopUpRequest(_Model):
    amount_micro_usd: Annotated[StrictInt, Field(ge=25000000, le=1000000000)]
    threshold_micro_usd: Annotated[StrictInt, Field(ge=1000000, le=999000000)]
    limit: AutoTopUpLimit | None = None


class AutoTopUpRequestDict(TypedDict, closed=True):
    amount_micro_usd: Annotated[StrictInt, Field(ge=25000000, le=1000000000)]
    threshold_micro_usd: Annotated[StrictInt, Field(ge=1000000, le=999000000)]
    limit: NotRequired[AutoTopUpLimitDict | None]


class AutoTopUpRequestOptionsDict(TypedDict, closed=True):
    limit: NotRequired[AutoTopUpLimitDict | None]


class AwsRoleGrant(_Model):
    external_id: Annotated[str, Field(min_length=1)]
    quick_create_url: Annotated[str, Field(min_length=1)]
    role_name: Annotated[str, Field(min_length=1)]
    sandcovery_principal: Annotated[str, Field(min_length=1)]


class AzureRoleGrant(_Model):
    commands: list[Annotated[str, Field(min_length=1)]]
    issuer: Annotated[str, Field(min_length=1)]
    subject: Annotated[str, Field(min_length=1)]


class Badge(_Model):
    earned_at: UtcTimestamp | None
    id: Annotated[str, Field(min_length=1)]
    name: Annotated[str, Field(min_length=1)]
    progress: Annotated[StrictInt, Field(ge=0, le=9007199254740991)]
    target: Annotated[StrictInt, Field(ge=0, le=9007199254740991)]
    unit: Annotated[str, Field(min_length=1)]


class Balance(_Model):
    credit_balance_micro_usd: Annotated[StrictInt, Field(ge=-9007199254740991, le=9007199254740991)]
    plan: Plan | str
    remaining_vcpu_hours: float


class BenchmarkHistory(_Model):
    data: list[ProviderBenchmarkHistory]


class BenchmarkHistoryDay(_Model):
    day: UtcTimestamp
    probes: Annotated[StrictInt, Field(ge=0, le=9007199254740991)]
    probes_up: Annotated[StrictInt, Field(ge=0, le=9007199254740991)]


class BenchmarkHistoryResult(_Model):
    complete: StrictBool | None = None
    median: float | None
    metric: Annotated[str, Field(min_length=1)]
    runs: list[float]


class BenchmarkHistoryRun(_Model):
    benchmark_version: Annotated[StrictInt, Field(ge=0, le=9007199254740991)]
    ran_at: UtcTimestamp
    region: Annotated[str, Field(min_length=1)] | None
    size: Annotated[str, Field(min_length=1)]
    hourly_micro_usd: Annotated[StrictInt, Field(ge=0, le=9007199254740991)] | None
    results: list[BenchmarkHistoryResult]


class BenchmarkResult(_Model):
    complete: StrictBool | None = None
    failure: str | None
    median: float | None
    metric: Annotated[str, Field(min_length=1)]
    runs: list[float]


class Billing(_Model):
    can_request_regional_code: Literal[True] | None = None
    auto_top_up: AutoTopUp
    credit_balance_micro_usd: Annotated[StrictInt, Field(ge=-9007199254740991, le=9007199254740991)]
    credits_on_sale: StrictBool
    enterprise_price: ProPrice | None
    github_enterprise: StrictBool
    hosted_agent_prices: HostedAgentPrices | None
    hosted_agents: HostedAgentSlots
    open_source: OpenSourceGrant | None
    plan: Plan | str
    plan_billers: list[PlanBiller | str]
    plan_choices: list[BillingPlanChoicesItem] | None = None
    plan_ends_at: UtcTimestamp | None = None
    plan_past_due: StrictBool | None = None
    plan_source: PlanSource | str | None
    pro_price: ProPrice | None
    snapshot_storage_gb: float | None = None
    student: StudentGrant | None = None
    startup: StartupGrant | None
    startup_application: StartupApplication | None
    top_up_on_sale: StrictBool | None = None


class BillingPlanChoicesItem(_Model):
    plan: SubscriptionPlan | str
    price: ProPrice


class BillingPortalSession(_Model):
    url: str


class BodyTooLargeError(_Model):
    error: Literal["body_too_large"]
    message: str


class BodyTooLargeErrorProblem(_Model):
    error: Literal["body_too_large"]
    message: str
    status: Annotated[StrictInt, Field(ge=-9007199254740991, le=9007199254740991)]
    type: Literal["about:blank"] | str
    detail: str


class BoxCpu(_Model):
    cores: float
    load_average: tuple[float, float, float]
    usage_percent: Annotated[float, Field(ge=0, le=100)]


class BoxDisk(_Model):
    mount: str
    total_bytes: Annotated[StrictInt, Field(ge=0, le=9007199254740991)]
    used_bytes: Annotated[StrictInt, Field(ge=0, le=9007199254740991)]


class BoxGpu(_Model):
    index: Annotated[StrictInt, Field(ge=0, le=9007199254740991)]
    memory_total_bytes: Annotated[StrictInt, Field(ge=0, le=9007199254740991)]
    memory_used_bytes: Annotated[StrictInt, Field(ge=0, le=9007199254740991)]
    name: str
    power_watts: float | None
    temperature_celsius: float | None
    utilization_percent: Annotated[float, Field(ge=0, le=100)]


class BoxMemory(_Model):
    swap_total_bytes: Annotated[StrictInt, Field(ge=0, le=9007199254740991)]
    swap_used_bytes: Annotated[StrictInt, Field(ge=0, le=9007199254740991)]
    total_bytes: Annotated[StrictInt, Field(ge=0, le=9007199254740991)]
    used_bytes: Annotated[StrictInt, Field(ge=0, le=9007199254740991)]


class BoxMonitor(_Model):
    cpu: BoxCpu
    disks: list[BoxDisk]
    gpus: list[BoxGpu]
    memory: BoxMemory
    network: BoxNetwork
    processes: list[BoxProcess]
    read_at: UtcTimestamp
    sample_ms: Annotated[StrictInt, Field(ge=0, le=9007199254740991)]
    sandbox_id: str
    start_directory: str
    uptime_seconds: Annotated[float, Field(ge=0)]


class BoxNetwork(_Model):
    receive_bytes_per_second: Annotated[float, Field(ge=0)]
    received_bytes: Annotated[StrictInt, Field(ge=0, le=9007199254740991)]
    sent_bytes: Annotated[StrictInt, Field(ge=0, le=9007199254740991)]
    transmit_bytes_per_second: Annotated[float, Field(ge=0)]


class BoxProcess(_Model):
    command: str
    cpu_percent: Annotated[float, Field(ge=0)]
    memory_bytes: Annotated[StrictInt, Field(ge=0, le=9007199254740991)]
    pid: Annotated[StrictInt, Field(ge=0, le=9007199254740991)]
    state: str
    threads: Annotated[StrictInt, Field(ge=0, le=9007199254740991)]


class BoxSnapshot(_Model):
    cpu_cores: float
    cpu_usage_percent: Annotated[float, Field(ge=0, le=100)]
    disk_total_bytes: Annotated[StrictInt, Field(ge=0, le=9007199254740991)]
    disk_used_bytes: Annotated[StrictInt, Field(ge=0, le=9007199254740991)]
    gpu_memory_total_bytes: Annotated[StrictInt, Field(ge=0, le=9007199254740991)] | None
    gpu_memory_used_bytes: Annotated[StrictInt, Field(ge=0, le=9007199254740991)] | None
    gpu_utilization_percent: Annotated[float, Field(ge=0, le=100)] | None
    load_average_1m: float
    memory_total_bytes: Annotated[StrictInt, Field(ge=0, le=9007199254740991)]
    memory_used_bytes: Annotated[StrictInt, Field(ge=0, le=9007199254740991)]
    read_at: UtcTimestamp
    receive_bytes_per_second: Annotated[float, Field(ge=0)]
    transmit_bytes_per_second: Annotated[float, Field(ge=0)]


class BoxSnapshotList(_Model):
    data: list[BoxSnapshot]
    sandbox_id: str


class BrandImage(_Model):
    backdrop: StrictBool
    dark: ThemeBrandImage
    light: ThemeBrandImage
    source_url: str
    url: str


class CapyKey(_Model):
    key: Key
    secret: str
    renew_before: UtcTimestamp | None = None


class CatalogArchitectures(_Model):
    detail: str | None
    read_at: UtcTimestamp | None = None
    source_url: str | None
    value: list[ArchitecturePick | str]


class CatalogBenchmarkTerms(_Model):
    detail: str | None
    read_at: UtcTimestamp | None = None
    source_url: str | None
    value: Literal["barred", "conditional", "no_bar_found"] | str


class CatalogBrandTerms(_Model):
    detail: str | None
    read_at: UtcTimestamp | None = None
    source_url: str | None
    value: Literal["barred", "conditional", "no_bar_found"] | str


class CatalogFlag(_Model):
    detail: str | None
    read_at: UtcTimestamp | None = None
    source_url: str | None
    value: StrictBool


class CatalogGpus(_Model):
    detail: str | None
    read_at: UtcTimestamp | None = None
    source_url: str | None
    value: list[CatalogGpusValueItem]


class CatalogGpusValueItem(_Model):
    hourly_micro_usd: Annotated[StrictInt, Field(ge=0, le=9007199254740991)] | None
    name: str


class CatalogLimit(_Model):
    detail: str | None
    read_at: UtcTimestamp | None = None
    source_url: str | None
    value: Annotated[StrictInt, Field(ge=0, le=9007199254740991)] | None


class CatalogList(_Model):
    detail: str | None
    read_at: UtcTimestamp | None = None
    source_url: str | None
    value: list[str]


class CatalogOperatingSystems(_Model):
    detail: str | None
    read_at: UtcTimestamp | None = None
    source_url: str | None
    value: list[OperatingSystem]


class CatalogText(_Model):
    detail: str | None
    read_at: UtcTimestamp | None = None
    source_url: str | None
    value: str


class CiAccount(_Model):
    account: Annotated[str, Field(min_length=1)]


class CiAccountList(_Model):
    data: list[CiAccount]


class CiInstallation(_Model):
    account: Annotated[str, Field(min_length=1)]
    api_key_id: str
    installation_id: Annotated[StrictInt, Field(ge=1, le=9007199254740991)]
    linked_at: UtcTimestamp


class CiInstallationList(_Model):
    data: list[CiInstallation]


class CiJobCompleted(_Model):
    completed_at: UtcTimestamp | None
    conclusion: CiJobConclusion | None
    cost_micro_usd: Annotated[StrictInt, Field(ge=0, le=9007199254740991)] | None
    duration_ms: Annotated[StrictInt, Field(ge=0, le=9007199254740991)] | None
    github_hosted_cost_micro_usd: Annotated[StrictInt, Field(ge=0, le=9007199254740991)] | None
    id: str
    job_name: str
    payer: SandboxPayer | str | None = None
    provider: Provider | None
    queued_at: UtcTimestamp
    repository: Annotated[str, Field(min_length=1)]
    runner_end_reason: Literal["destroyed", "expired", "gone"] | str | None = None
    runner_error: str | None
    runner_failures: list[CiRunnerFailure]
    runner_label: Annotated[str, Field(min_length=1)]
    sandbox_id: str | None
    started_at: UtcTimestamp | None
    status: Literal["completed"]
    wait_ms: Annotated[StrictInt, Field(ge=0, le=9007199254740991)] | None
    workflow_job_id: Annotated[StrictInt, Field(ge=1, le=9007199254740991)]
    workflow_run_id: Annotated[StrictInt, Field(ge=1, le=9007199254740991)]


class CiJobInProgress(_Model):
    completed_at: None
    conclusion: None
    cost_micro_usd: Annotated[StrictInt, Field(ge=0, le=9007199254740991)] | None
    duration_ms: None
    github_hosted_cost_micro_usd: None
    id: str
    job_name: str
    payer: SandboxPayer | str | None = None
    provider: Provider | None
    queued_at: UtcTimestamp
    repository: Annotated[str, Field(min_length=1)]
    runner_end_reason: Literal["destroyed", "expired", "gone"] | str | None = None
    runner_error: str | None
    runner_failures: list[CiRunnerFailure]
    runner_label: Annotated[str, Field(min_length=1)]
    sandbox_id: str | None
    started_at: UtcTimestamp | None
    status: Literal["in_progress"]
    wait_ms: Annotated[StrictInt, Field(ge=0, le=9007199254740991)] | None
    workflow_job_id: Annotated[StrictInt, Field(ge=1, le=9007199254740991)]
    workflow_run_id: Annotated[StrictInt, Field(ge=1, le=9007199254740991)]


class CiJobList(_Model):
    data: list[CiJob]
    next_cursor: str | None


class CiJobQueued(_Model):
    completed_at: None
    conclusion: None
    cost_micro_usd: Annotated[StrictInt, Field(ge=0, le=9007199254740991)] | None
    duration_ms: None
    github_hosted_cost_micro_usd: None
    id: str
    job_name: str
    payer: SandboxPayer | str | None = None
    provider: Provider | None
    queued_at: UtcTimestamp
    repository: Annotated[str, Field(min_length=1)]
    runner_end_reason: Literal["destroyed", "expired", "gone"] | str | None = None
    runner_error: str | None
    runner_failures: list[CiRunnerFailure]
    runner_label: Annotated[str, Field(min_length=1)]
    sandbox_id: str | None
    started_at: None
    status: Literal["queued"]
    wait_ms: None
    workflow_job_id: Annotated[StrictInt, Field(ge=1, le=9007199254740991)]
    workflow_run_id: Annotated[StrictInt, Field(ge=1, le=9007199254740991)]


class CiProvider(_Model):
    capacity: Literal["own", "free", "sandcovery"] | str
    docker: StrictBool | None = None
    lane: CiLane | str
    provider: Provider
    until: UtcTimestamp | None


class CiProviderList(_Model):
    data: list[CiProvider]
    givenOut: Literal["aws", "sandworm"] | str | None = None
    plan: Plan | str


class CiRunnerFailure(_Model):
    provider: Provider
    reason: str
    step: Literal["create", "start"] | str


class ClaimAccountlessRequest(_Model):
    organization_id: Annotated[str, Field(min_length=1)]
    token: Annotated[str, Field(min_length=1)]


class ClaimAccountlessRequestDict(TypedDict, closed=True):
    organization_id: Annotated[str, Field(min_length=1)]
    token: Annotated[str, Field(min_length=1)]


class ClaimedOrganization(_Model):
    organization_id: Annotated[str, Field(min_length=1)]


class ConcurrencyLimitReachedError(_Model):
    concurrency_cap: Annotated[StrictInt, Field(ge=0, le=9007199254740991)]
    error: Literal["concurrency_limit_reached"]
    message: str


class ConcurrencyLimitReachedErrorProblem(_Model):
    concurrency_cap: Annotated[StrictInt, Field(ge=0, le=9007199254740991)]
    error: Literal["concurrency_limit_reached"]
    message: str
    status: Annotated[StrictInt, Field(ge=-9007199254740991, le=9007199254740991)]
    type: Literal["about:blank"] | str
    detail: str


class ConflictError(_Model):
    error: Literal["conflict"]
    message: str
    reason: Literal["no_provider_credential"] | str | None = None
    sandbox_status: SandboxStatus | str | None = None


class ConflictErrorProblem(_Model):
    error: Literal["conflict"]
    message: str
    reason: Literal["no_provider_credential"] | str | None = None
    sandbox_status: SandboxStatus | str | None = None
    status: Annotated[StrictInt, Field(ge=-9007199254740991, le=9007199254740991)]
    type: Literal["about:blank"] | str
    detail: str


class ConnectGitlabProjectRequest(_Model):
    project: Annotated[str, Field(min_length=1)]
    token: Annotated[str, Field(min_length=1)]


class ConnectGitlabProjectRequestDict(TypedDict, closed=True):
    project: Annotated[str, Field(min_length=1)]
    token: Annotated[str, Field(min_length=1)]


class CreateAgentRequest(_Model):
    checkout_session_id: Annotated[str, Field(min_length=1)] | None = None
    hosted: StrictBool | None = None
    intent: str | None = None
    preset: Annotated[str, Field(min_length=1)]
    routing: AgentRouting | None = None


class CreateAgentRequestDict(TypedDict, closed=True):
    checkout_session_id: NotRequired[Annotated[str, Field(min_length=1)] | None]
    hosted: NotRequired[StrictBool]
    intent: NotRequired[str | None]
    preset: Annotated[str, Field(min_length=1)]
    routing: NotRequired[AgentRoutingDict]


class CreateAgentRequestOptionsDict(TypedDict, closed=True):
    checkout_session_id: NotRequired[Annotated[str, Field(min_length=1)] | None]
    hosted: NotRequired[StrictBool]
    intent: NotRequired[str | None]
    routing: NotRequired[AgentRoutingDict]


class CreateAttempt(_Model):
    duration_ms: Annotated[StrictInt, Field(ge=0, le=9007199254740991)]
    failure: CreateAttemptFailure | None
    provider: Provider
    started_at: UtcTimestamp


class CreateAttemptFailure(_Model):
    message: str
    reason: CreateFailureReason | str


class CreateKeyRequest(_Model):
    allowed_providers: Annotated[list[Provider], Field(min_length=1)] | None = None
    expires_at: UtcTimestamp | None = None
    for_user_id: Annotated[str, Field(min_length=1)] | None = None
    kind: Literal["api", "management"] | None = None
    max_concurrent_sandboxes: Annotated[StrictInt, Field(ge=1, le=9007199254740991)] | None = None
    max_ttl_seconds: Annotated[StrictInt, Field(ge=1, le=9007199254740991)] | None = None
    name: Annotated[str, Field(min_length=3, max_length=64)]
    spend_limit: SpendLimit | None = None


class CreateKeyRequestDict(TypedDict, closed=True):
    allowed_providers: NotRequired[Annotated[list[Provider], Field(min_length=1)] | None]
    expires_at: NotRequired[UtcTimestamp | None]
    for_user_id: NotRequired[Annotated[str, Field(min_length=1)] | None]
    kind: NotRequired[Literal["api", "management"]]
    max_concurrent_sandboxes: NotRequired[Annotated[StrictInt, Field(ge=1, le=9007199254740991)] | None]
    max_ttl_seconds: NotRequired[Annotated[StrictInt, Field(ge=1, le=9007199254740991)] | None]
    name: Annotated[str, Field(min_length=3, max_length=64)]
    spend_limit: NotRequired[SpendLimitDict | None]


class CreateKeyRequestOptionsDict(TypedDict, closed=True):
    allowed_providers: NotRequired[Annotated[list[Provider], Field(min_length=1)] | None]
    expires_at: NotRequired[UtcTimestamp | None]
    for_user_id: NotRequired[Annotated[str, Field(min_length=1)] | None]
    kind: NotRequired[Literal["api", "management"]]
    max_concurrent_sandboxes: NotRequired[Annotated[StrictInt, Field(ge=1, le=9007199254740991)] | None]
    max_ttl_seconds: NotRequired[Annotated[StrictInt, Field(ge=1, le=9007199254740991)] | None]
    spend_limit: NotRequired[SpendLimitDict | None]


class CreateOAuthAppRequest(_Model):
    name: Annotated[str, Field(min_length=1, max_length=64)]
    redirect_uris: Annotated[list[str], Field(min_length=1, max_length=10)]


class CreateOAuthAppRequestDict(TypedDict, closed=True):
    name: Annotated[str, Field(min_length=1, max_length=64)]
    redirect_uris: Annotated[list[str], Field(min_length=1, max_length=10)]


class CreateSandboxHeaders(_Model):
    idempotency_key: Annotated[Annotated[str, Field(min_length=1, max_length=255)] | None, Field(alias="idempotency-key")] = None


class CreateSandboxRequest(_Model):
    arch: ArchitecturePick | None = None
    auto_extend: StrictBool | None = None
    disk_mib: Annotated[StrictInt, Field(ge=1024, le=9007199254740991)] | None = None
    docker: StrictBool | None = None
    egress: EgressPolicy | None = None
    env: dict[str, str] | None = None
    gpu: Gpu | None = None
    idle_timeout_seconds: Annotated[StrictInt, Field(ge=60, le=9007199254740991)] | None = None
    image: Annotated[str, Field(min_length=1)] | None = None
    image_optional: StrictBool | None = None
    os: OperatingSystemPick | None = None
    ports: Annotated[list[Annotated[StrictInt, Field(ge=1, le=65535)]], Field(max_length=8)] | None = None
    region: Region | None = None
    size_optional: StrictBool | None = None
    ttl_seconds: Annotated[StrictInt, Field(ge=60, le=86400)] | None = None
    slug: Slug | None = None
    slugs: Annotated[list[Slug], Field(min_length=1, max_length=8)] | None = None
    api_key_id: str | None = None
    market: Literal["spot", "on_demand"] | None = None
    name: Annotated[str, Field(min_length=1, max_length=128)] | None = None
    provider: ProviderPreferences | None = None
    snapshot_id: str | None = None
    template_id: str | None = None


class CreateSandboxRequestDict(TypedDict, closed=True):
    arch: NotRequired[ArchitecturePick | None]
    auto_extend: NotRequired[StrictBool | None]
    disk_mib: NotRequired[Annotated[StrictInt, Field(ge=1024, le=9007199254740991)] | None]
    docker: NotRequired[StrictBool | None]
    egress: NotRequired[EgressPolicyDict | None]
    env: NotRequired[dict[str, str] | None]
    gpu: NotRequired[GpuDict | None]
    idle_timeout_seconds: NotRequired[Annotated[StrictInt, Field(ge=60, le=9007199254740991)] | None]
    image: NotRequired[Annotated[str, Field(min_length=1)] | None]
    image_optional: NotRequired[StrictBool | None]
    os: NotRequired[OperatingSystemPick | None]
    ports: NotRequired[Annotated[list[Annotated[StrictInt, Field(ge=1, le=65535)]], Field(max_length=8)] | None]
    region: NotRequired[Region | None]
    size_optional: NotRequired[StrictBool | None]
    ttl_seconds: NotRequired[Annotated[StrictInt, Field(ge=60, le=86400)] | None]
    slug: NotRequired[Slug | Machine | None]
    slugs: NotRequired[Annotated[Sequence[Slug | Machine], Field(min_length=1, max_length=8)] | None]
    api_key_id: NotRequired[str | None]
    market: NotRequired[Literal["spot", "on_demand"] | None]
    name: NotRequired[Annotated[str, Field(min_length=1, max_length=128)] | None]
    provider: NotRequired[ProviderPreferencesDict | None]
    snapshot_id: NotRequired[str | None]
    template_id: NotRequired[str | None]


class CreateUsageShareRequest(_Model):
    figures: Annotated[list[UsageShareFigure], Field(min_length=1, max_length=6)]
    period: UsagePeriod


class CreateUsageShareRequestDict(TypedDict, closed=True):
    figures: Annotated[list[UsageShareFigure], Field(min_length=1, max_length=6)]
    period: UsagePeriod


class CreatedKey(_Model):
    key: Key
    secret: str


class CreatedWebhook(_Model):
    created_at: UtcTimestamp
    events: list[Literal["sandbox.running", "sandbox.destroyed", "sandbox.create_failed", "sandbox.paused", "sandbox.resumed"] | str]
    url: str
    secret: Annotated[str, Field(min_length=1)]


class CredentialChoice(_Model):
    label: Annotated[str, Field(min_length=1)]
    value: Annotated[str, Field(min_length=1)]


class CredentialChoices(_Model):
    data: list[CredentialChoice]
    preselected: Annotated[str, Field(min_length=1)] | None


class CredentialField(_Model):
    choices: list[CredentialChoice]
    help: Annotated[str, Field(min_length=1)] | None
    label: Annotated[str, Field(min_length=1)]
    listed: StrictBool
    name: Annotated[str, Field(min_length=1)]
    preselected: Annotated[str, Field(min_length=1)] | None
    required: StrictBool
    secret: StrictBool


class CredentialRejectedError(_Model):
    error: Literal["credential_rejected"]
    field: Annotated[str, Field(min_length=1)] | None
    message: str


class CredentialRejectedErrorProblem(_Model):
    error: Literal["credential_rejected"]
    field: Annotated[str, Field(min_length=1)] | None
    message: str
    status: Annotated[StrictInt, Field(ge=-9007199254740991, le=9007199254740991)]
    type: Literal["about:blank"] | str
    detail: str


class CreditCheckout(_Model):
    url: str


class CreditPurchaseRequest(_Model):
    amount_micro_usd: Annotated[StrictInt, Field(ge=25000000, le=1000000000)]


class CreditPurchaseRequestDict(TypedDict, closed=True):
    amount_micro_usd: Annotated[StrictInt, Field(ge=25000000, le=1000000000)]


class CreditTerms(_Model):
    fee_fixed_micro_usd: Annotated[StrictInt, Field(ge=0, le=9007199254740991)]
    fee_rate_basis_points: Annotated[StrictInt, Field(ge=0, le=9007199254740991)]
    fee_waived_from_micro_usd: Annotated[StrictInt, Field(ge=0, le=9007199254740991)]
    max_micro_usd: Annotated[StrictInt, Field(ge=0, le=9007199254740991)]
    min_micro_usd: Annotated[StrictInt, Field(ge=0, le=9007199254740991)]


class DetachedExec(_Model):
    started_at: UtcTimestamp


class DetachedExecRequest(_Model):
    command: Annotated[str, Field(min_length=1)]
    cwd: Annotated[str, Field(min_length=1)] | None = None
    env: dict[str, str] | None = None


class DetachedExecRequestDict(TypedDict, closed=True):
    command: Annotated[str, Field(min_length=1)]
    cwd: NotRequired[Annotated[str, Field(min_length=1)] | None]
    env: NotRequired[dict[str, str] | None]


class DetachedExecRequestOptionsDict(TypedDict, closed=True):
    cwd: NotRequired[Annotated[str, Field(min_length=1)] | None]
    env: NotRequired[dict[str, str] | None]


class DeviceSignIn(_Model):
    device_code: Annotated[str, Field(min_length=1)]
    expires_in: Annotated[StrictInt, Field(ge=0, le=9007199254740991)]
    interval: Annotated[StrictInt, Field(ge=0, le=9007199254740991)]
    user_code: Annotated[str, Field(min_length=1)]
    verification_uri: Annotated[str, Field(min_length=1)]


class DeviceSignInPick(_Model):
    choice: str
    pool: Annotated[str, Field(min_length=1)]


class DeviceSignInPickDict(TypedDict, closed=True):
    choice: str
    pool: Annotated[str, Field(min_length=1)]


class DeviceSignInPoll(_Model):
    device_code: Annotated[str, Field(min_length=1)]


class DeviceSignInPollDict(TypedDict, closed=True):
    device_code: Annotated[str, Field(min_length=1)]


class DeviceSignInPool(_Model):
    id: Annotated[str, Field(min_length=1)]
    name: Annotated[str, Field(min_length=1)]


class DeviceSignInStateChoose(_Model):
    choice: str
    pools: list[DeviceSignInPool]
    state: Literal["choose"]


class DeviceSignInStateLinked(_Model):
    credential: ProviderCredential
    state: Literal["linked"]


class DeviceSignInStatePending(_Model):
    state: Literal["pending"]


class EgressPolicyAllowAll(_Model):
    mode: Literal["allow_all"]


class EgressPolicyAllowAllDict(TypedDict, closed=True):
    mode: Literal["allow_all"]


class EgressPolicyAllowlist(_Model):
    destinations: Annotated[list[Annotated[str, Field(min_length=1)]], Field(min_length=1)]
    mode: Literal["allowlist"]


class EgressPolicyAllowlistDict(TypedDict, closed=True):
    destinations: Annotated[list[Annotated[str, Field(min_length=1)]], Field(min_length=1)]
    mode: Literal["allowlist"]


class EgressPolicyDenyAll(_Model):
    mode: Literal["deny_all"]


class EgressPolicyDenyAllDict(TypedDict, closed=True):
    mode: Literal["deny_all"]


class Energy(_Model):
    comparisons: list[EnergyComparisonsItem]
    watt_hours: Annotated[float, Field(ge=0)]


class EnergyComparisonsItem(_Model):
    duration: Annotated[str, Field(min_length=1)]
    reference: Literal["Chernobyl", "Hoover Dam", "V8 Engine", "Usain Bolt"] | str
    watts: Annotated[float, Field(ge=0)]


class Estimate(_Model):
    capacity: list[Literal["own", "free", "sandcovery"] | str]
    hourly_micro_usd: Annotated[StrictInt, Field(ge=0, le=9007199254740991)]
    payer: list[EstimatePayer | str] | None = None
    price_market: Literal["on_demand"] | str | None = None
    provider: Provider
    rate_card_version: str
    slug: Slug
    ttl_micro_usd: Annotated[StrictInt, Field(ge=0, le=9007199254740991)]


class EstimateList(_Model):
    data: list[Estimate]
    unpriced_providers: list[Provider] | None = None


class EstimateRequest(_Model):
    arch: ArchitecturePick | None = None
    auto_extend: StrictBool | None = None
    disk_mib: Annotated[StrictInt, Field(ge=1024, le=9007199254740991)] | None = None
    docker: StrictBool | None = None
    egress: EgressPolicy | None = None
    env: dict[str, str] | None = None
    gpu: Gpu | None = None
    idle_timeout_seconds: Annotated[StrictInt, Field(ge=60, le=9007199254740991)] | None = None
    image: Annotated[str, Field(min_length=1)] | None = None
    image_optional: StrictBool | None = None
    os: OperatingSystemPick | None = None
    ports: Annotated[list[Annotated[StrictInt, Field(ge=1, le=65535)]], Field(max_length=8)] | None = None
    region: Region | None = None
    size_optional: StrictBool | None = None
    ttl_seconds: Annotated[StrictInt, Field(ge=60, le=86400)] | None = None
    slug: Slug | None = None
    slugs: Annotated[list[Slug], Field(min_length=1, max_length=8)] | None = None
    api_key_id: str | None = None
    market: Literal["spot", "on_demand"] | None = None
    name: Annotated[str, Field(min_length=1, max_length=128)] | None = None
    provider: ProviderPreferences | None = None
    snapshot_id: str | None = None
    template_id: str | None = None


class EstimateRequestDict(TypedDict, closed=True):
    arch: NotRequired[ArchitecturePick | None]
    auto_extend: NotRequired[StrictBool | None]
    disk_mib: NotRequired[Annotated[StrictInt, Field(ge=1024, le=9007199254740991)] | None]
    docker: NotRequired[StrictBool | None]
    egress: NotRequired[EgressPolicyDict | None]
    env: NotRequired[dict[str, str] | None]
    gpu: NotRequired[GpuDict | None]
    idle_timeout_seconds: NotRequired[Annotated[StrictInt, Field(ge=60, le=9007199254740991)] | None]
    image: NotRequired[Annotated[str, Field(min_length=1)] | None]
    image_optional: NotRequired[StrictBool | None]
    os: NotRequired[OperatingSystemPick | None]
    ports: NotRequired[Annotated[list[Annotated[StrictInt, Field(ge=1, le=65535)]], Field(max_length=8)] | None]
    region: NotRequired[Region | None]
    size_optional: NotRequired[StrictBool | None]
    ttl_seconds: NotRequired[Annotated[StrictInt, Field(ge=60, le=86400)] | None]
    slug: NotRequired[Slug | Machine | None]
    slugs: NotRequired[Annotated[Sequence[Slug | Machine], Field(min_length=1, max_length=8)] | None]
    api_key_id: NotRequired[str | None]
    market: NotRequired[Literal["spot", "on_demand"] | None]
    name: NotRequired[Annotated[str, Field(min_length=1, max_length=128)] | None]
    provider: NotRequired[ProviderPreferencesDict | None]
    snapshot_id: NotRequired[str | None]
    template_id: NotRequired[str | None]


class ExecEventError(_Model):
    message: str
    provider: Provider
    type: Literal["error"]


class ExecEventExit(_Model):
    duration_ms: Annotated[StrictInt, Field(ge=0, le=9007199254740991)]
    exit_code: Annotated[StrictInt, Field(ge=-9007199254740991, le=9007199254740991)]
    type: Literal["exit"]
    timeout_seconds: Annotated[StrictInt, Field(ge=-9007199254740991, le=9007199254740991)] | None = None
    timed_out: StrictBool | None = None


class ExecEventStderr(_Model):
    data: str
    type: Literal["stderr"]


class ExecEventStdout(_Model):
    data: str
    type: Literal["stdout"]


class ExecRequest(_Model):
    command: Annotated[str, Field(min_length=1)]
    cwd: Annotated[str, Field(min_length=1)] | None = None
    env: dict[str, str] | None = None
    cap_timeout: StrictBool | None = None
    command_id: CommandId | None = None
    timeout_seconds: Annotated[StrictInt, Field(ge=1, le=86400)] | None = None


class ExecRequestDict(TypedDict, closed=True):
    command: Annotated[str, Field(min_length=1)]
    cwd: NotRequired[Annotated[str, Field(min_length=1)] | None]
    env: NotRequired[dict[str, str] | None]
    cap_timeout: NotRequired[StrictBool]
    command_id: NotRequired[CommandId | None]
    timeout_seconds: NotRequired[Annotated[StrictInt, Field(ge=1, le=86400)] | None]


class ExecRequestOptionsDict(TypedDict, closed=True):
    cwd: NotRequired[Annotated[str, Field(min_length=1)] | None]
    env: NotRequired[dict[str, str] | None]
    cap_timeout: NotRequired[StrictBool]
    command_id: NotRequired[CommandId | None]
    timeout_seconds: NotRequired[Annotated[StrictInt, Field(ge=1, le=86400)] | None]


class ExecResult(_Model):
    duration_ms: Annotated[StrictInt, Field(ge=0, le=9007199254740991)]
    exit_code: Annotated[StrictInt, Field(ge=-9007199254740991, le=9007199254740991)]
    stderr: str
    stdout: str
    timeout_seconds: Annotated[StrictInt, Field(ge=-9007199254740991, le=9007199254740991)] | None = None
    timed_out: StrictBool | None = None


class ExecSandboxRequest(_Model):
    command: Annotated[str, Field(min_length=1)]
    cwd: Annotated[str, Field(min_length=1)] | None = None
    env: dict[str, str] | None = None
    cap_timeout: StrictBool | None = None
    command_id: CommandId | None = None
    timeout_seconds: Annotated[StrictInt, Field(ge=1, le=86400)] | None = None
    max_output_bytes: Annotated[StrictInt, Field(ge=1024, le=1048576)] | None = None


class ExecSandboxRequestDict(TypedDict, closed=True):
    command: Annotated[str, Field(min_length=1)]
    cwd: NotRequired[Annotated[str, Field(min_length=1)] | None]
    env: NotRequired[dict[str, str] | None]
    cap_timeout: NotRequired[StrictBool]
    command_id: NotRequired[CommandId | None]
    timeout_seconds: NotRequired[Annotated[StrictInt, Field(ge=1, le=86400)] | None]
    max_output_bytes: NotRequired[Annotated[StrictInt, Field(ge=1024, le=1048576)] | None]


class ExecSandboxRequestOptionsDict(TypedDict, closed=True):
    cwd: NotRequired[Annotated[str, Field(min_length=1)] | None]
    env: NotRequired[dict[str, str] | None]
    cap_timeout: NotRequired[StrictBool]
    command_id: NotRequired[CommandId | None]
    timeout_seconds: NotRequired[Annotated[StrictInt, Field(ge=1, le=86400)] | None]
    max_output_bytes: NotRequired[Annotated[StrictInt, Field(ge=1024, le=1048576)] | None]


class ExtendSandboxRequest(_Model):
    ttl_seconds: Annotated[StrictInt, Field(ge=60, le=86400)]


class ExtendSandboxRequestDict(TypedDict, closed=True):
    ttl_seconds: Annotated[StrictInt, Field(ge=60, le=86400)]


class FileDetails(_Model):
    modified_at: UtcTimestamp | None
    name: str
    path: str
    size_bytes: Annotated[StrictInt, Field(ge=0, le=9007199254740991)] | None
    type: FileEntryType | str
    target: FileTarget | None


class FileEntry(_Model):
    modified_at: UtcTimestamp | None
    name: str
    path: str
    size_bytes: Annotated[StrictInt, Field(ge=0, le=9007199254740991)] | None
    type: FileEntryType | str


class FileList(_Model):
    entries: list[FileEntry]
    path: str


class FileTarget(_Model):
    size_bytes: Annotated[StrictInt, Field(ge=0, le=9007199254740991)] | None
    type: FileEntryType | str


class ForbiddenError(_Model):
    error: Literal["forbidden"]
    message: str


class ForbiddenErrorProblem(_Model):
    error: Literal["forbidden"]
    message: str
    status: Annotated[StrictInt, Field(ge=-9007199254740991, le=9007199254740991)]
    type: Literal["about:blank"] | str
    detail: str


class FullLeaderboard(_Model):
    anonymous_entries: list[AnonymousLeaderboardEntry]
    entries: list[LeaderboardEntry]
    energy: Energy
    sandbox_counts: FullLeaderboardSandboxCounts
    total_vcpu_seconds: Annotated[StrictInt, Field(ge=0, le=9007199254740991)]


class FullLeaderboardSandboxCounts(_Model):
    all_time: Annotated[StrictInt, Field(ge=0, le=9007199254740991)]
    last_24_hours: Annotated[StrictInt, Field(ge=0, le=9007199254740991)]


class GithubInstallation(_Model):
    account: str
    account_id: Annotated[StrictInt, Field(ge=1, le=9007199254740991)]
    api_key_id: str
    installation_id: Annotated[StrictInt, Field(ge=1, le=9007199254740991)]
    linked_at: UtcTimestamp


class GithubInstallationList(_Model):
    data: list[GithubInstallation]


class GitlabProject(_Model):
    api_key_id: str
    created_at: UtcTimestamp
    path: str
    project_id: Annotated[StrictInt, Field(ge=-9007199254740991, le=9007199254740991)]


class GitlabProjectList(_Model):
    data: list[GitlabProject]


class GoogleRoleGrant(_Model):
    commands: list[Annotated[str, Field(min_length=1)]]
    provisioner_id: Annotated[str, Field(min_length=1)]
    service_account: Annotated[str, Field(min_length=1)]


class Gpu(_Model):
    count: Annotated[StrictInt, Field(ge=1, le=8)]
    type: GpuType


class GpuDict(TypedDict, closed=True):
    count: Annotated[StrictInt, Field(ge=1, le=8)]
    type: GpuType


class HackathonBoard(_Model):
    entries: list[HackathonBoardEntry]
    total_vcpu_seconds: Annotated[StrictInt, Field(ge=0, le=9007199254740991)]


class HackathonBoardEntry(_Model):
    organization: SharedStatsOrganization | None
    share: StatsShare | None
    vcpu_seconds: Annotated[StrictInt, Field(ge=0, le=9007199254740991)]


class Health(_Model):
    checks: HealthChecks
    ok: Literal[True]
    version: str


class HealthChecks(_Model):
    keys: StrictBool
    postgres: StrictBool


class HostedAgentBox(_Model):
    disk_gib: Annotated[StrictInt, Field(ge=0, le=9007199254740991)] | None
    home_disk_gib: Annotated[StrictInt, Field(ge=0, le=9007199254740991)] | None
    memory_mib: Annotated[StrictInt, Field(le=9007199254740991)]
    provider: Provider_2
    size: Annotated[str, Field(min_length=1)]
    vcpus: float


class HostedAgentCheckout(_Model):
    url: str


class HostedAgentCheckoutRequest(_Model):
    intent: str | None = None
    interval: HostedAgentInterval
    preset: Annotated[str, Field(min_length=1)]


class HostedAgentCheckoutRequestDict(TypedDict, closed=True):
    intent: NotRequired[str | None]
    interval: HostedAgentInterval
    preset: Annotated[str, Field(min_length=1)]


class HostedAgentCheckoutRequestOptionsDict(TypedDict, closed=True):
    intent: NotRequired[str | None]


class HostedAgentPrices(_Model):
    month: ProPrice | None
    year: ProPrice | None


class HostedAgentSlots(_Model):
    box: HostedAgentBox | None = None
    in_use: Annotated[StrictInt, Field(ge=0, le=9007199254740991)]
    included: Annotated[StrictInt, Field(ge=0, le=9007199254740991)]
    limit: Annotated[StrictInt, Field(ge=0, le=9007199254740991)] | None
    purchased: Annotated[StrictInt, Field(ge=0, le=9007199254740991)]


class HostedSlotAvailableError(_Model):
    error: Literal["hosted_slot_available"]
    message: str


class HostedSlotAvailableErrorProblem(_Model):
    error: Literal["hosted_slot_available"]
    message: str
    status: Annotated[StrictInt, Field(ge=-9007199254740991, le=9007199254740991)]
    type: Literal["about:blank"] | str
    detail: str


class Hostname(_Model):
    host: str
    machine_token: str
    name: Annotated[str, Field(min_length=1)]
    port: Annotated[StrictInt, Field(ge=1, le=65535)] | None
    url: str


class HostnameDraw(_Model):
    name: Annotated[str, Field(min_length=1)]


class HostnameRequest(_Model):
    name: Annotated[str, Field(min_length=1)]
    port: Annotated[StrictInt, Field(ge=1, le=65535)]


class HostnameRequestDict(TypedDict, closed=True):
    name: Annotated[str, Field(min_length=1)]
    port: Annotated[StrictInt, Field(ge=1, le=65535)]


class InsufficientCreditError(_Model):
    balance_micro_usd: Annotated[StrictInt, Field(ge=-9007199254740991, le=9007199254740991)]
    error: Literal["insufficient_credit"]
    hold_micro_usd: Annotated[StrictInt, Field(ge=0, le=9007199254740991)]
    message: str


class InsufficientCreditErrorProblem(_Model):
    balance_micro_usd: Annotated[StrictInt, Field(ge=-9007199254740991, le=9007199254740991)]
    error: Literal["insufficient_credit"]
    hold_micro_usd: Annotated[StrictInt, Field(ge=0, le=9007199254740991)]
    message: str
    status: Annotated[StrictInt, Field(ge=-9007199254740991, le=9007199254740991)]
    type: Literal["about:blank"] | str
    detail: str


class InvalidRequestError(_Model):
    error: Literal["invalid_request"]
    message: str
    reason: Literal["is_directory"] | str | None = None


class InvalidRequestErrorProblem(_Model):
    error: Literal["invalid_request"]
    message: str
    reason: Literal["is_directory"] | str | None = None
    status: Annotated[StrictInt, Field(ge=-9007199254740991, le=9007199254740991)]
    type: Literal["about:blank"] | str
    detail: str


class KeptAliveSandbox(_Model):
    call_again_in_seconds: Annotated[StrictInt, Field(ge=1, le=9007199254740991)] | None
    sandbox: Sandbox


class KeyApi(_Model):
    created_at: UtcTimestamp
    deleted_at: UtcTimestamp | None = None
    expires_at: UtcTimestamp | None
    for_user_id: str | None = None
    id: str
    last_used_at: UtcTimestamp | None
    name: str
    revoked: StrictBool
    revoked_at: UtcTimestamp | None
    allowed_providers: list[Provider] | None
    max_concurrent_sandboxes: Annotated[StrictInt, Field(ge=1, le=9007199254740991)] | None
    max_ttl_seconds: Annotated[StrictInt, Field(ge=1, le=9007199254740991)] | None
    spend_limit: SpendLimit | None
    kind: Literal["api"]
    spend: KeyApiSpend


class KeyApiSpend(_Model):
    resets_at: UtcTimestamp | None
    spent_micro_usd: Annotated[StrictInt, Field(ge=0, le=9007199254740991)]


class KeyList(_Model):
    data: list[Key]


class KeyManagement(_Model):
    created_at: UtcTimestamp
    deleted_at: UtcTimestamp | None = None
    expires_at: UtcTimestamp | None
    for_user_id: str | None = None
    id: str
    last_used_at: UtcTimestamp | None
    name: str
    revoked: StrictBool
    revoked_at: UtcTimestamp | None
    allowed_providers: None
    max_concurrent_sandboxes: None
    max_ttl_seconds: None
    spend: KeyManagementSpend
    spend_limit: None
    kind: Literal["management"]


class KeyManagementSpend(_Model):
    resets_at: None
    spent_micro_usd: Literal[0]


class KeyPerson(_Model):
    created_at: UtcTimestamp
    deleted_at: UtcTimestamp | None = None
    expires_at: UtcTimestamp | None
    for_user_id: str | None = None
    id: str
    last_used_at: UtcTimestamp | None
    name: str
    revoked: StrictBool
    revoked_at: UtcTimestamp | None
    allowed_providers: None
    max_concurrent_sandboxes: None
    max_ttl_seconds: None
    spend: KeyManagementSpend
    spend_limit: None
    kind: Literal["person"]


class Leaderboard(_Model):
    entries: list[LeaderboardEntry]
    energy: Energy
    total_vcpu_seconds: Annotated[StrictInt, Field(ge=0, le=9007199254740991)]


class LeaderboardEntry(_Model):
    organization: SharedStatsOrganization
    share: StatsShare
    vcpu_seconds: Annotated[StrictInt, Field(ge=0, le=9007199254740991)]
    watt_hours: Annotated[float, Field(ge=0)]


class LiveCheckResult(_Model):
    check: Annotated[str, Field(min_length=1)]
    checked_at: UtcTimestamp
    result: LiveCheckOutcome | str
    account_limit: AccountLimit | None


class LiveSandboxes(_Model):
    accrued_micro_usd: Annotated[StrictInt, Field(ge=0, le=9007199254740991)]
    api_key_id: str | None
    gpus: Annotated[StrictInt, Field(ge=0, le=9007199254740991)]
    hourly_micro_usd: Annotated[StrictInt, Field(ge=0, le=9007199254740991)]
    memory_mib: Annotated[StrictInt, Field(ge=0, le=9007199254740991)]
    provider: Provider | None
    sandbox_count: Annotated[StrictInt, Field(ge=0, le=9007199254740991)]
    status: LiveSandboxStatus | str
    vcpus: Annotated[StrictInt, Field(ge=0, le=9007199254740991)]


class LiveUsage(_Model):
    at: UtcTimestamp
    data: list[LiveSandboxes]


class MonthlyCost(_Model):
    hourly_micro_usd: Annotated[StrictInt, Field(ge=0, le=9007199254740991)]
    monthly_micro_usd: Annotated[StrictInt, Field(ge=0, le=9007199254740991)]
    plan_name: Annotated[str, Field(min_length=1)] | None
    provider: Provider
    rate_card_basis: RateCardBasis | str
    rate_card_source_url: str
    rate_card_version: str
    slug: PricedSlug


class MonthlyCostList(_Model):
    by_use: MonthlyCostListByUse | None = None
    data: list[MonthlyCost]
    slug: PricedSlug


class MonthlyCostListByUse(_Model):
    cheapest_monthly_micro_usd: Annotated[StrictInt, Field(ge=0, le=9007199254740991)]
    median_monthly_micro_usd: Annotated[StrictInt, Field(ge=0, le=9007199254740991)]


class NoHostedAgentSlotError(_Model):
    error: Literal["no_hosted_agent_slot"]
    in_use: Annotated[StrictInt, Field(ge=0, le=9007199254740991)]
    included: Annotated[StrictInt, Field(ge=0, le=9007199254740991)]
    limit: Annotated[StrictInt, Field(ge=0, le=9007199254740991)] | None
    message: str
    purchased: Annotated[StrictInt, Field(ge=0, le=9007199254740991)]
    reason: Literal["taken", "payment_processing"] | str


class NoHostedAgentSlotErrorProblem(_Model):
    error: Literal["no_hosted_agent_slot"]
    in_use: Annotated[StrictInt, Field(ge=0, le=9007199254740991)]
    included: Annotated[StrictInt, Field(ge=0, le=9007199254740991)]
    limit: Annotated[StrictInt, Field(ge=0, le=9007199254740991)] | None
    message: str
    purchased: Annotated[StrictInt, Field(ge=0, le=9007199254740991)]
    reason: Literal["taken", "payment_processing"] | str
    status: Annotated[StrictInt, Field(ge=-9007199254740991, le=9007199254740991)]
    type: Literal["about:blank"] | str
    detail: str


class NoProviderAvailableError(_Model):
    attempts: list[CreateAttempt]
    error: Literal["no_provider_available"]
    message: str


class NoProviderAvailableErrorProblem(_Model):
    attempts: list[CreateAttempt]
    error: Literal["no_provider_available"]
    message: str
    status: Annotated[StrictInt, Field(ge=-9007199254740991, le=9007199254740991)]
    type: Literal["about:blank"] | str
    detail: str


class NotFoundError(_Model):
    error: Literal["not_found"]
    message: str
    reason: Literal["path_not_found", "sandbox_not_found"] | str | None = None


class NotFoundErrorProblem(_Model):
    error: Literal["not_found"]
    message: str
    reason: Literal["path_not_found", "sandbox_not_found"] | str | None = None
    status: Annotated[StrictInt, Field(ge=-9007199254740991, le=9007199254740991)]
    type: Literal["about:blank"] | str
    detail: str


class OAuthApp(_Model):
    authorize_url: str | None = None
    client_id: Annotated[str, Field(min_length=1)]
    created_at: UtcTimestamp
    id: Annotated[str, Field(min_length=1)]
    name: str
    redirect_uris: list[str]
    token_url: str


class OAuthAppList(_Model):
    data: list[OAuthApp]


class Offer(_Model):
    cap_vcpu_seconds: Annotated[StrictInt, Field(ge=0, le=9007199254740991)]
    keys_counted: Annotated[StrictInt, Field(ge=0, le=9007199254740991)]
    keys_needed: Annotated[StrictInt, Field(ge=0, le=9007199254740991)]
    month_used_up: StrictBool
    provider: Provider_1
    remaining_vcpu_seconds: Annotated[StrictInt, Field(ge=0, le=9007199254740991)]
    resets_at: UtcTimestamp | None = None
    used_vcpu_seconds: Annotated[StrictInt, Field(ge=0, le=9007199254740991)]
    vcpu_seconds_per_key: Annotated[StrictInt, Field(ge=0, le=9007199254740991)]
    x_post_counted: StrictBool


class OpenSourceClaimRequest(_Model):
    repository_id: Annotated[StrictInt, Field(ge=1, le=9007199254740991)]


class OpenSourceClaimRequestDict(TypedDict, closed=True):
    repository_id: Annotated[StrictInt, Field(ge=1, le=9007199254740991)]


class OpenSourceGrant(_Model):
    claimed_at: UtcTimestamp
    repository_full_name: Annotated[str, Field(min_length=1)]
    repository_url: Annotated[str, Field(min_length=1)]


class OpenSourceRepository(_Model):
    claim: OpenSourceClaim | str
    full_name: Annotated[str, Field(min_length=1)]
    html_url: Annotated[str, Field(min_length=1)]
    id: Annotated[StrictInt, Field(ge=1, le=9007199254740991)]
    license_spdx_id: Annotated[str, Field(min_length=1)]
    stars: Annotated[StrictInt, Field(ge=0, le=9007199254740991)]


class OpenSourceRepositoryList(_Model):
    data: list[OpenSourceRepository]


class PipelineRun(_Model):
    event: Literal["push", "pull_request"] | str
    failed_step: str | None
    finished_at: UtcTimestamp | None
    forge: Literal["github", "gitlab"] | str
    id: str
    ref: str
    rerun_id: str | None
    repository: str
    sandbox_id: str | None
    sha: str
    started_at: UtcTimestamp
    status: Literal["running", "succeeded", "failed", "errored", "cancelled"] | str
    parallel: list[PipelineRunParallelItem]
    log: str | None


class PipelineRunList(_Model):
    data: list[PipelineRunSummary]
    next_cursor: str | None


class PipelineRunParallelItem(_Model):
    name: str
    sandbox_id: str | None


class PipelineRunSummary(_Model):
    event: Literal["push", "pull_request"] | str
    failed_step: str | None
    finished_at: UtcTimestamp | None
    forge: Literal["github", "gitlab"] | str
    id: str
    ref: str
    rerun_id: str | None
    repository: str
    sandbox_id: str | None
    sha: str
    started_at: UtcTimestamp
    status: Literal["running", "succeeded", "failed", "errored", "cancelled"] | str


class PortPreview(_Model):
    expires_at: UtcTimestamp | None
    headers: dict[str, str]
    machine_token: str
    port: Annotated[StrictInt, Field(ge=1, le=65535)]
    url: str


class Pricing(_Model):
    credits: CreditTerms
    enterprise_price: ProPrice | None
    hosted_agent_prices: HostedAgentPrices | None
    hosted_agents_on_sale: StrictBool | None = None
    pro_price: ProPrice | None
    regional_pro_offer: RegionalProOffer | None = None


class ProPrice(_Model):
    interval: ProInterval | str
    micro_usd: Annotated[StrictInt, Field(ge=0, le=9007199254740991)]


class ProblemReportReceipt(_Model):
    granted_vcpu_hours: Annotated[StrictInt, Field(ge=0, le=9007199254740991)]


class ProblemReportRequest(_Model):
    message: Annotated[str, Field(max_length=2000)]
    path: Annotated[str, Field(max_length=200)] | None = None


class ProblemReportRequestDict(TypedDict, closed=True):
    message: Annotated[str, Field(max_length=2000)]
    path: NotRequired[Annotated[str, Field(max_length=200)] | None]


class ProblemReportRequestOptionsDict(TypedDict, closed=True):
    path: NotRequired[Annotated[str, Field(max_length=200)] | None]


class Process(_Model):
    command: str
    created_at: UtcTimestamp
    exit_code: Annotated[StrictInt, Field(ge=-9007199254740991, le=9007199254740991)] | None
    exited_at: UtcTimestamp | None
    id: str
    sandbox_id: str
    signal: str | None
    status: ProcessStatus | str
    terminal: ProcessTerminal | None


class ProcessRequest(_Model):
    command: Annotated[str, Field(min_length=1, max_length=131071)]
    cwd: Annotated[str, Field(min_length=1)] | None = None
    env: dict[str, str] | None = None
    terminal: ProcessTerminal | None = None


class ProcessRequestDict(TypedDict, closed=True):
    command: Annotated[str, Field(min_length=1, max_length=131071)]
    cwd: NotRequired[Annotated[str, Field(min_length=1)] | None]
    env: NotRequired[dict[str, str] | None]
    terminal: NotRequired[ProcessTerminalDict | None]


class ProcessRequestOptionsDict(TypedDict, closed=True):
    cwd: NotRequired[Annotated[str, Field(min_length=1)] | None]
    env: NotRequired[dict[str, str] | None]
    terminal: NotRequired[ProcessTerminalDict | None]


class ProcessTerminal(_Model):
    cols: Annotated[StrictInt, Field(ge=1, le=65535)]
    rows: Annotated[StrictInt, Field(ge=1, le=65535)]
    stderr: StrictBool
    stdin: StrictBool
    stdout: StrictBool


class ProcessTerminalDict(TypedDict, closed=True):
    cols: Annotated[StrictInt, Field(ge=1, le=65535)]
    rows: Annotated[StrictInt, Field(ge=1, le=65535)]
    stderr: StrictBool
    stdin: StrictBool
    stdout: StrictBool


class ProviderBenchmarkHistory(_Model):
    days: list[BenchmarkHistoryDay]
    name: str
    provider: Provider
    runs: list[BenchmarkHistoryRun]
    start_metric: Literal["create_to_first_command", "idle_start"] | str | None = None


class ProviderBenchmarkRun(_Model):
    arch: str | None
    benchmark_version: Annotated[StrictInt, Field(ge=0, le=9007199254740991)]
    cloudflare_colo: Annotated[str, Field(min_length=1)] | None
    country: Annotated[str, Field(min_length=1)] | None
    cpu_model: Annotated[str, Field(min_length=1)] | None
    disk_mib: Annotated[StrictInt, Field(ge=0, le=9007199254740991)] | None
    kernel: Annotated[str, Field(min_length=1)] | None
    cost_micro_usd: Annotated[StrictInt, Field(ge=0, le=9007199254740991)] | None
    direct_io: StrictBool | None
    failure: str | None
    file_system: str | None
    hourly_micro_usd: Annotated[StrictInt, Field(ge=0, le=9007199254740991)] | None = None
    memory_mib: Annotated[StrictInt, Field(ge=0, le=9007199254740991)] | None
    ran_at: UtcTimestamp
    region: Annotated[str, Field(min_length=1)] | None
    results: list[BenchmarkResult]
    size: Annotated[str, Field(min_length=1)]
    vcpu: Annotated[StrictInt, Field(ge=0, le=9007199254740991)] | None
    virtualization: Annotated[str, Field(min_length=1)] | None


class ProviderBenchmarkRun_1(_Model):
    arch: str | None
    benchmark_version: Annotated[StrictInt, Field(ge=0, le=9007199254740991)]
    cloudflare_colo: Annotated[str, Field(min_length=1)] | None
    country: Annotated[str, Field(min_length=1)] | None
    cpu_model: Annotated[str, Field(min_length=1)] | None
    disk_mib: Annotated[StrictInt, Field(ge=0, le=9007199254740991)] | None
    kernel: Annotated[str, Field(min_length=1)] | None
    cost_micro_usd: Annotated[StrictInt, Field(ge=0, le=9007199254740991)] | None
    direct_io: StrictBool | None
    failure: str | None
    file_system: str | None
    hourly_micro_usd: Annotated[StrictInt, Field(ge=0, le=9007199254740991)] | None = None
    memory_mib: Annotated[StrictInt, Field(ge=0, le=9007199254740991)] | None
    ran_at: UtcTimestamp
    region: Annotated[str, Field(min_length=1)] | None
    results: list[BenchmarkResult]
    size: Annotated[str, Field(min_length=1)]
    vcpu: Annotated[StrictInt, Field(ge=0, le=9007199254740991)] | None
    virtualization: Annotated[str, Field(min_length=1)] | None


class ProviderBoard(_Model):
    data: list[ProviderBoardEntry]
    unlisted: list[UnlistedProvider]


class ProviderBoardEntry(_Model):
    benchmarks: ProviderBenchmarkRun | None
    create_latency_ms: ProviderCatalogEntryCreateLatencyMs
    console_url: str | None
    credential_fields: list[CredentialField]
    device_sign_in: StrictBool
    redirect_sign_in: StrictBool
    docs_only_adapter: StrictBool
    favicon: BrandImage | None
    features: ProviderFeatures
    free_allowance: CatalogText | None = None
    gpu_prices: list[ProviderBoardEntryGpuPricesItem]
    home_directory: str
    home_url: str
    working_directory: str
    incidents: VendorIncidentRead | None
    live_checks: list[LiveCheckResult]
    name: str
    no_benchmark_reason: NoBenchmarkReason | str | None
    prices: list[ProviderBoardEntryPricesItem]
    proven: StrictBool | None = None
    provider: Provider
    rate_card_basis: RateCardBasis | str
    rate_card_detail: str | None
    rate_card_source_url: str
    rate_card_version: str
    security: ProviderSecurity
    setup_url: str | None
    sizes: list[StandardSize]
    start_requirement: Literal["card", "prepaid_balance", "paid_plan"] | str | None = None
    status: ProviderStatus | str
    status_feed: StrictBool
    status_url: str | None
    updated_at: UtcTimestamp
    uptime: ProviderCatalogEntryUptime


class ProviderBoardEntryGpuPricesItem(_Model):
    hourly_micro_usd: Annotated[StrictInt, Field(ge=0, le=9007199254740991)]
    type: GpuType


class ProviderBoardEntryPricesItem(_Model):
    hourly_micro_usd: Annotated[StrictInt, Field(ge=0, le=9007199254740991)]
    size: StandardSize


class ProviderCatalog(_Model):
    data: list[ProviderCatalogEntry]
    unlisted_benchmarks: list[ProviderCatalogEntry_1] | None = None


class ProviderCatalogEntryBrand(_Model):
    favicon: BrandImage | None
    logo: BrandImage | None


class ProviderCatalogEntryCapabilities(_Model):
    ci_runner: CatalogFlag | None
    custom_image: CatalogFlag | None
    environment: CatalogFlag | None
    files: CatalogFlag | None
    idle_timeout: CatalogFlag | None
    pause: CatalogFlag | None
    ports: CatalogFlag | None
    snapshot: CatalogFlag | None
    streamed_exec: CatalogFlag | None


class ProviderCatalogEntryCapabilities_1(_Model):
    ci_runner: CatalogFlag | None
    custom_image: CatalogFlag | None
    environment: CatalogFlag | None
    files: CatalogFlag | None
    idle_timeout: CatalogFlag | None
    pause: CatalogFlag | None
    ports: CatalogFlag | None
    snapshot: CatalogFlag | None
    streamed_exec: CatalogFlag | None


class ProviderCatalogEntryCreateLatencyMs(_Model):
    p50: Annotated[StrictInt, Field(ge=0, le=9007199254740991)] | None
    p95: Annotated[StrictInt, Field(ge=0, le=9007199254740991)] | None


class ProviderCatalogEntryDiskPrice(_Model):
    detail: str | None
    gb_month_micro_usd: Annotated[StrictInt, Field(ge=0, le=9007199254740991)] | None
    kind: DiskPriceKind | str
    read_at: UtcTimestamp | None = None
    source_url: str


class ProviderCatalogEntryLimits(_Model):
    max_disk_mib: CatalogLimit | None
    max_memory_mib: CatalogLimit | None
    max_ttl_seconds: CatalogLimit | None
    max_vcpu: CatalogLimit | None


class ProviderCatalogEntryLimits_1(_Model):
    max_disk_mib: CatalogLimit | None
    max_memory_mib: CatalogLimit | None
    max_ttl_seconds: CatalogLimit | None
    max_vcpu: CatalogLimit | None


class ProviderCatalogEntryLinks(_Model):
    docs_url: str
    home_url: str
    pricing_url: str
    security_url: str | None
    status_url: str | None
    terms_url: str


class ProviderCatalogEntryMeasured(_Model):
    adapter_source_urls: list[str]
    architectures: CatalogArchitectures | None = None
    benchmarks: ProviderBenchmarkRun | None
    billing: CatalogText | None
    brand: ProviderCatalogEntryBrand
    capabilities: ProviderCatalogEntryCapabilities
    create_latency_ms: ProviderCatalogEntryCreateLatencyMs
    credential_fields: list[CredentialField]
    disk_price: ProviderCatalogEntryDiskPrice | None
    defunct: StrictBool | None = None
    docs_only_adapter: StrictBool
    egress_modes: CatalogList | None
    gpus: CatalogGpus | None
    incidents: VendorIncidentRead | None
    limits: ProviderCatalogEntryLimits
    links: ProviderCatalogEntryLinks
    live_checks: list[LiveCheckResult]
    measured_at: UtcTimestamp | None
    measurement: Literal["measured"]
    name: str
    no_benchmark_reason: NoBenchmarkReason | str | None
    no_route_reason: CatalogText | None = None
    operating_systems: ProviderCatalogEntryOperatingSystems
    policy: ProviderCatalogEntryPolicy
    prices: list[ProviderCatalogEntryPricesItem]
    proven: StrictBool | None = None
    provider: Provider
    rate_card_basis: RateCardBasis | str | None = None
    rates: ProviderCatalogEntryRates | None
    regions: CatalogList | None
    routed: StrictBool
    sizes: CatalogText | None
    status: ProviderStatus | str
    uptime: ProviderCatalogEntryUptime


class ProviderCatalogEntryNotMeasured(_Model):
    adapter_source_urls: list[str]
    architectures: CatalogArchitectures | None = None
    benchmarks: ProviderBenchmarkRun | None
    billing: CatalogText | None
    brand: ProviderCatalogEntryBrand
    capabilities: ProviderCatalogEntryCapabilities
    create_latency_ms: ProviderCatalogEntry_1NotMeasuredCreateLatencyMs
    credential_fields: list[CredentialField]
    disk_price: ProviderCatalogEntryDiskPrice | None
    defunct: StrictBool | None = None
    docs_only_adapter: StrictBool
    egress_modes: CatalogList | None
    gpus: CatalogGpus | None
    incidents: VendorIncidentRead | None
    limits: ProviderCatalogEntryLimits
    links: ProviderCatalogEntryLinks
    live_checks: list[LiveCheckResult]
    measured_at: None
    measurement: Literal["not_measured"]
    name: str
    no_benchmark_reason: NoBenchmarkReason | str | None
    no_route_reason: CatalogText | None = None
    operating_systems: ProviderCatalogEntryOperatingSystems
    policy: ProviderCatalogEntryPolicy
    prices: list[ProviderCatalogEntryPricesItem]
    proven: StrictBool | None = None
    provider: Provider
    rate_card_basis: RateCardBasis | str | None = None
    rates: ProviderCatalogEntryRates | None
    regions: CatalogList | None
    routed: StrictBool
    sizes: CatalogText | None
    status: ProviderStatus | str
    uptime: ProviderCatalogEntryUptime


class ProviderCatalogEntryOperatingSystems(_Model):
    ci_runner: CatalogOperatingSystems | None
    sandbox: CatalogOperatingSystems | None


class ProviderCatalogEntryOperatingSystems_1(_Model):
    ci_runner: CatalogOperatingSystems | None
    sandbox: CatalogOperatingSystems | None


class ProviderCatalogEntryPolicy(_Model):
    benchmark_terms: CatalogBenchmarkTerms
    brand_terms: CatalogBrandTerms
    compliance: SecurityList | None
    data_location: SecurityDataLocation | None
    free_allowance: CatalogText | None
    isolation: SecurityText | None
    payment_required: CatalogFlag | None
    plan_required: CatalogFlag | None
    read_at: UtcTimestamp
    sla: CatalogText | None


class ProviderCatalogEntryPolicy_1(_Model):
    benchmark_terms: CatalogBenchmarkTerms
    brand_terms: CatalogBrandTerms
    compliance: SecurityList | None
    data_location: SecurityDataLocation | None
    free_allowance: CatalogText | None
    isolation: SecurityText | None
    payment_required: CatalogFlag | None
    plan_required: CatalogFlag | None
    read_at: UtcTimestamp
    sla: CatalogText | None


class ProviderCatalogEntryPricesItem(_Model):
    hourly_micro_usd: Annotated[StrictInt, Field(ge=0, le=9007199254740991)] | None
    offered: StrictBool | None
    size: StandardSize


class ProviderCatalogEntryRates(_Model):
    as_of: UtcTimestamp
    basis: RateCardBasis | str
    detail: str | None
    memory_gib_hour_micro_usd: Annotated[StrictInt, Field(ge=0, le=9007199254740991)]
    read_at: UtcTimestamp | None = None
    source_url: str
    vcpu_hour_micro_usd: Annotated[StrictInt, Field(ge=0, le=9007199254740991)]


class ProviderCatalogEntryUptime(_Model):
    last_15_minutes: Annotated[float, Field(ge=0, le=1)] | None
    last_24_hours: Annotated[float, Field(ge=0, le=1)] | None
    last_7_days: Annotated[float, Field(ge=0, le=1)] | None


class ProviderCatalogEntry_1Measured(_Model):
    adapter_source_urls: list[str]
    architectures: CatalogArchitectures | None = None
    benchmarks: ProviderBenchmarkRun_1 | None
    billing: CatalogText | None
    brand: ProviderCatalogEntryBrand
    capabilities: ProviderCatalogEntryCapabilities_1
    create_latency_ms: ProviderCatalogEntryCreateLatencyMs
    credential_fields: list[CredentialField]
    disk_price: ProviderCatalogEntryDiskPrice | None
    defunct: StrictBool | None = None
    docs_only_adapter: StrictBool
    egress_modes: CatalogList | None
    gpus: CatalogGpus | None
    incidents: VendorIncidentRead | None
    limits: ProviderCatalogEntryLimits_1
    links: ProviderCatalogEntryLinks
    live_checks: list[LiveCheckResult]
    measured_at: UtcTimestamp | None
    measurement: Literal["measured"]
    name: str
    no_benchmark_reason: NoBenchmarkReason | str | None
    no_route_reason: CatalogText | None = None
    operating_systems: ProviderCatalogEntryOperatingSystems_1
    policy: ProviderCatalogEntryPolicy_1
    prices: list[ProviderCatalogEntryPricesItem]
    proven: StrictBool | None = None
    provider: Provider
    rate_card_basis: RateCardBasis | str | None = None
    rates: ProviderCatalogEntryRates | None
    regions: CatalogList | None
    routed: StrictBool
    sizes: CatalogText | None
    status: ProviderStatus | str
    uptime: ProviderCatalogEntryUptime


class ProviderCatalogEntry_1NotMeasured(_Model):
    adapter_source_urls: list[str]
    architectures: CatalogArchitectures | None = None
    benchmarks: ProviderBenchmarkRun_1 | None
    billing: CatalogText | None
    brand: ProviderCatalogEntryBrand
    capabilities: ProviderCatalogEntryCapabilities_1
    create_latency_ms: ProviderCatalogEntry_1NotMeasuredCreateLatencyMs
    credential_fields: list[CredentialField]
    disk_price: ProviderCatalogEntryDiskPrice | None
    defunct: StrictBool | None = None
    docs_only_adapter: StrictBool
    egress_modes: CatalogList | None
    gpus: CatalogGpus | None
    incidents: VendorIncidentRead | None
    limits: ProviderCatalogEntryLimits_1
    links: ProviderCatalogEntryLinks
    live_checks: list[LiveCheckResult]
    measured_at: None
    measurement: Literal["not_measured"]
    name: str
    no_benchmark_reason: NoBenchmarkReason | str | None
    no_route_reason: CatalogText | None = None
    operating_systems: ProviderCatalogEntryOperatingSystems_1
    policy: ProviderCatalogEntryPolicy_1
    prices: list[ProviderCatalogEntryPricesItem]
    proven: StrictBool | None = None
    provider: Provider
    rate_card_basis: RateCardBasis | str | None = None
    rates: ProviderCatalogEntryRates | None
    regions: CatalogList | None
    routed: StrictBool
    sizes: CatalogText | None
    status: ProviderStatus | str
    uptime: ProviderCatalogEntryUptime


class ProviderCatalogEntry_1NotMeasuredCreateLatencyMs(_Model):
    p50: None
    p95: None


class ProviderCredential(_Model):
    created_at: UtcTimestamp
    hint: str
    id: str
    paused: StrictBool
    provider: Provider
    updated_at: UtcTimestamp


class ProviderCredentialList(_Model):
    data: list[ProviderCredential]


class ProviderError(_Model):
    error: Literal["provider_error"]
    message: str
    provider: Provider


class ProviderErrorProblem(_Model):
    error: Literal["provider_error"]
    message: str
    provider: Provider
    status: Annotated[StrictInt, Field(ge=-9007199254740991, le=9007199254740991)]
    type: Literal["about:blank"] | str
    detail: str


class ProviderFeatures(_Model):
    architectures: list[ArchitecturePick | str] | None = None
    custom_image: StrictBool
    delete_file: StrictBool
    detached_exec: StrictBool
    docker: StrictBool | None = None
    egress_detail: str | None = None
    egress_modes: list[EgressMode]
    extend: StrictBool | None = None
    files: StrictBool
    gpu_types: list[GpuType]
    idle_timeout: StrictBool
    max_disk_mib: Annotated[StrictInt, Field(ge=0, le=9007199254740991)] | None
    max_memory_mib: Annotated[StrictInt, Field(ge=0, le=9007199254740991)]
    max_ttl_seconds: Annotated[StrictInt, Field(ge=0, le=9007199254740991)]
    max_upload_bytes: Annotated[StrictInt, Field(ge=0, le=9007199254740991)] | None = None
    max_vcpu: Annotated[StrictInt, Field(ge=0, le=9007199254740991)]
    operating_system: OperatingSystem
    pause: StrictBool
    ports: StrictBool
    regions: list[Region]
    reserved_ports: list[Annotated[StrictInt, Field(ge=1, le=65535)]]
    snapshot: StrictBool
    streamed_exec: StrictBool


class ProviderPreferences(_Model):
    allow_fallbacks: StrictBool | None = None
    ignore: list[Provider] | None = None
    only: list[Provider] | None = None
    order: list[Provider] | None = None
    sort: Annotated[ProviderSort | str, AnyTextFromJson()] | None = None


class ProviderPreferencesDict(TypedDict, closed=True):
    allow_fallbacks: NotRequired[StrictBool | None]
    ignore: NotRequired[list[Provider] | None]
    only: NotRequired[list[Provider] | None]
    order: NotRequired[list[Provider] | None]
    sort: NotRequired[ProviderSort | None]


class ProviderSecurity(_Model):
    compliance: SecurityList | None
    data_location: SecurityDataLocation | None
    isolation: SecurityText | None


class ProviderUptimeDay(_Model):
    day: UtcTimestamp
    start_time_p50_ms: Annotated[StrictInt, Field(ge=0, le=9007199254740991)] | None
    uptime: Annotated[float, Field(ge=0, le=1)]


class ProviderUptimeHistory(_Model):
    last_30_days: ProviderUptimeWindow
    last_90_days: ProviderUptimeWindow
    provider: Provider


class ProviderUptimeWindow(_Model):
    data: list[ProviderUptimeDay]
    start_time_p50_ms: Annotated[StrictInt, Field(ge=0, le=9007199254740991)] | None
    uptime: Annotated[float, Field(ge=0, le=1)] | None


class ProvisionAccountlessRequest(_Model):
    source: Annotated[str, Field(min_length=1, max_length=100)] | None = None


class ProvisionAccountlessRequestDict(TypedDict, closed=True):
    source: NotRequired[Annotated[str, Field(min_length=1, max_length=100)] | None]


class RateLimitedError(_Model):
    error: Literal["rate_limited"]
    message: str


class RateLimitedErrorProblem(_Model):
    error: Literal["rate_limited"]
    message: str
    status: Annotated[StrictInt, Field(ge=-9007199254740991, le=9007199254740991)]
    type: Literal["about:blank"] | str
    detail: str


class RedirectSignIn(_Model):
    authorize_url: Annotated[str, Field(min_length=1)]
    ticket: str


class RedirectSignInAnswer(_Model):
    code: Annotated[str, Field(min_length=1)]
    iss: Annotated[str, Field(min_length=1)]
    state: Annotated[str, Field(min_length=1)]
    ticket: str


class RedirectSignInAnswerDict(TypedDict, closed=True):
    code: Annotated[str, Field(min_length=1)]
    iss: Annotated[str, Field(min_length=1)]
    state: Annotated[str, Field(min_length=1)]
    ticket: str


class RegionalProOffer(_Model):
    discounted_monthly_micro_usd: Annotated[StrictInt, Field(ge=-9007199254740991, le=9007199254740991)]
    monthly_micro_usd: Annotated[StrictInt, Field(ge=-9007199254740991, le=9007199254740991)]
    percent_off: Annotated[StrictInt, Field(ge=-9007199254740991, le=9007199254740991)]


class RelayAck(_Model):
    offset: Annotated[StrictInt, Field(ge=-9007199254740991, le=9007199254740991)]
    stream: Literal["stdin"]
    type: Literal["ack"]


class RelayExit(_Model):
    code: Annotated[StrictInt, Field(ge=-9007199254740991, le=9007199254740991)]
    signal: str | None
    type: Literal["exit"]


class RelayPresence(_Model):
    type: Literal["ready", "waiting"]


class ReverificationRequiredError(_Model):
    error: Literal["reverification_required"]
    message: str


class ReverificationRequiredErrorProblem(_Model):
    error: Literal["reverification_required"]
    message: str
    status: Annotated[StrictInt, Field(ge=-9007199254740991, le=9007199254740991)]
    type: Literal["about:blank"] | str
    detail: str


class RoleGrantUnconfiguredError(_Model):
    error: Literal["role_grant_unconfigured"]
    message: str


class RoleGrantUnconfiguredErrorProblem(_Model):
    error: Literal["role_grant_unconfigured"]
    message: str
    status: Annotated[StrictInt, Field(ge=-9007199254740991, le=9007199254740991)]
    type: Literal["about:blank"] | str
    detail: str


class RouteLane(_Model):
    latency_ms: Annotated[StrictInt, Field(ge=0, le=9007199254740991)] | None
    name: str
    price_micros: Annotated[StrictInt, Field(ge=0, le=9007199254740991)] | None
    provider: str
    refusal: RouteRefusal | str | None
    uptime: float | None


class RoutePreview(_Model):
    candidates: list[RouteLane]
    default_keys: list[str]
    listed: list[RouteLane]
    offered: list[RouteSort | str]
    proof: RoutePreviewProof
    refusal: str | None = None
    regions: list[str]
    request: RoutePreviewRequest | None = None
    slug: str
    started: RouteLane | None
    stream: list[RoutePreviewStreamItem]
    terms: RoutePreviewTerms


class RoutePreviewProof(_Model):
    cheapest: RoutePreviewProofCheapest | None
    size: str


class RoutePreviewProofCheapest(_Model):
    name: str
    price_micros: Annotated[StrictInt, Field(ge=0, le=9007199254740991)]


class RoutePreviewRequest(_Model):
    slug: Slug
    os: OperatingSystemPick | str
    region: Region | None
    provider: RoutePreviewRequestProvider


class RoutePreviewRequestProvider(_Model):
    only: list[Provider]


class RoutePreviewStreamItem(_Model):
    size: str
    sorts: list[RoutePreviewStreamItemSortsItem]


class RoutePreviewStreamItemSortsItem(_Model):
    providers: list[str]
    slug: str
    sort: RouteSort | str


class RoutePreviewTerms(_Model):
    keys: list[str]
    region: str | None
    size: str
    sort: RouteSort | str


class SandboxCost(_Model):
    covered_micro_usd: Annotated[StrictInt, Field(ge=0, le=9007199254740991)] | None = None
    estimated_micro_usd: Annotated[StrictInt, Field(ge=0, le=9007199254740991)]
    hourly_micro_usd: Annotated[StrictInt, Field(ge=0, le=9007199254740991)]
    payer: SandboxPayer | str | None = None
    rate_card_version: str
    you_pay_micro_usd: Annotated[StrictInt, Field(ge=0, le=9007199254740991)] | None = None


class SandboxCreating(_Model):
    api_key_id: str | None
    attempts: list[CreateAttempt]
    auto_extend: StrictBool | None = None
    cost: SandboxCost
    created_at: UtcTimestamp
    disk_mib: Annotated[StrictInt, Field(ge=0, le=9007199254740991)] | None
    egress: EgressPolicy
    end_reason: None
    ended_at: None
    expires_at: UtcTimestamp
    gpu: Gpu | None
    hosted: StrictBool | None = None
    id: str
    idle_timeout_seconds: Annotated[StrictInt, Field(ge=0, le=9007199254740991)] | None
    image: str | None
    memory_mib: Annotated[StrictInt, Field(ge=0, le=9007199254740991)]
    name: str | None = None
    ports: list[Annotated[StrictInt, Field(ge=1, le=65535)]]
    provider: None
    provider_sandbox_id: None
    region: Region | None
    slug: None
    started_at: None
    status: Literal["creating"]
    template_id: str | None = None
    ttl_seconds: Annotated[StrictInt, Field(ge=0, le=9007199254740991)]
    vcpu: Annotated[StrictInt, Field(ge=0, le=9007199254740991)]


class SandboxDestroyed(_Model):
    api_key_id: str | None
    attempts: list[CreateAttempt]
    auto_extend: StrictBool | None = None
    cost: SandboxCost
    created_at: UtcTimestamp
    disk_mib: Annotated[StrictInt, Field(ge=0, le=9007199254740991)] | None
    egress: EgressPolicy
    end_reason: Literal["destroyed", "expired", "gone"] | str
    ended_at: UtcTimestamp
    expires_at: UtcTimestamp
    gpu: Gpu | None
    hosted: StrictBool | None = None
    id: str
    idle_timeout_seconds: Annotated[StrictInt, Field(ge=0, le=9007199254740991)] | None
    image: str | None
    memory_mib: Annotated[StrictInt, Field(ge=0, le=9007199254740991)]
    name: str | None = None
    ports: list[Annotated[StrictInt, Field(ge=1, le=65535)]]
    provider: Provider | None
    provider_sandbox_id: str | None
    region: Region | None
    slug: Slug | None
    started_at: UtcTimestamp | None
    status: Literal["destroyed"]
    template_id: str | None = None
    ttl_seconds: Annotated[StrictInt, Field(ge=0, le=9007199254740991)]
    vcpu: Annotated[StrictInt, Field(ge=0, le=9007199254740991)]


class SandboxDestroying(_Model):
    api_key_id: str | None
    attempts: list[CreateAttempt]
    auto_extend: StrictBool | None = None
    cost: SandboxCost
    created_at: UtcTimestamp
    disk_mib: Annotated[StrictInt, Field(ge=0, le=9007199254740991)] | None
    egress: EgressPolicy
    end_reason: None
    ended_at: None
    expires_at: UtcTimestamp
    gpu: Gpu | None
    hosted: StrictBool | None = None
    id: str
    idle_timeout_seconds: Annotated[StrictInt, Field(ge=0, le=9007199254740991)] | None
    image: str | None
    memory_mib: Annotated[StrictInt, Field(ge=0, le=9007199254740991)]
    name: str | None = None
    ports: list[Annotated[StrictInt, Field(ge=1, le=65535)]]
    provider: Provider
    provider_sandbox_id: str
    region: Region | None
    slug: Slug
    started_at: UtcTimestamp
    status: Literal["destroying"]
    template_id: str | None = None
    ttl_seconds: Annotated[StrictInt, Field(ge=0, le=9007199254740991)]
    vcpu: Annotated[StrictInt, Field(ge=0, le=9007199254740991)]


class SandboxEgress(_Model):
    reserved_bytes: Annotated[StrictInt, Field(ge=-9007199254740991, le=9007199254740991)] | None
    settled_bytes: Annotated[StrictInt, Field(ge=-9007199254740991, le=9007199254740991)] | None


class SandboxFailed(_Model):
    api_key_id: str | None
    attempts: list[CreateAttempt]
    auto_extend: StrictBool | None = None
    cost: SandboxCost
    created_at: UtcTimestamp
    disk_mib: Annotated[StrictInt, Field(ge=0, le=9007199254740991)] | None
    egress: EgressPolicy
    end_reason: Literal["create_failed"] | str
    ended_at: UtcTimestamp
    expires_at: UtcTimestamp
    gpu: Gpu | None
    hosted: StrictBool | None = None
    id: str
    idle_timeout_seconds: Annotated[StrictInt, Field(ge=0, le=9007199254740991)] | None
    image: str | None
    memory_mib: Annotated[StrictInt, Field(ge=0, le=9007199254740991)]
    name: str | None = None
    ports: list[Annotated[StrictInt, Field(ge=1, le=65535)]]
    provider: Provider | None
    provider_sandbox_id: str | None
    region: Region | None
    slug: Slug | None
    started_at: UtcTimestamp | None
    status: Literal["failed"]
    template_id: str | None = None
    ttl_seconds: Annotated[StrictInt, Field(ge=0, le=9007199254740991)]
    vcpu: Annotated[StrictInt, Field(ge=0, le=9007199254740991)]


class SandboxList(_Model):
    data: list[Sandbox]
    next_cursor: str | None


class SandboxPaused(_Model):
    api_key_id: str | None
    attempts: list[CreateAttempt]
    auto_extend: StrictBool | None = None
    cost: SandboxCost
    created_at: UtcTimestamp
    disk_mib: Annotated[StrictInt, Field(ge=0, le=9007199254740991)] | None
    egress: EgressPolicy
    end_reason: None
    ended_at: None
    expires_at: UtcTimestamp
    gpu: Gpu | None
    hosted: StrictBool | None = None
    id: str
    idle_timeout_seconds: Annotated[StrictInt, Field(ge=0, le=9007199254740991)] | None
    image: str | None
    memory_mib: Annotated[StrictInt, Field(ge=0, le=9007199254740991)]
    name: str | None = None
    ports: list[Annotated[StrictInt, Field(ge=1, le=65535)]]
    provider: Provider
    provider_sandbox_id: str
    region: Region | None
    slug: Slug
    started_at: UtcTimestamp
    status: Literal["paused"]
    template_id: str | None = None
    ttl_seconds: Annotated[StrictInt, Field(ge=0, le=9007199254740991)]
    vcpu: Annotated[StrictInt, Field(ge=0, le=9007199254740991)]


class SandboxReuse(_Model):
    decision: Literal["reuse", "resume", "replace"] | str
    reason: Literal["ended", "ends_soon", "image"] | str | None


class SandboxRunning(_Model):
    api_key_id: str | None
    attempts: list[CreateAttempt]
    auto_extend: StrictBool | None = None
    cost: SandboxCost
    created_at: UtcTimestamp
    disk_mib: Annotated[StrictInt, Field(ge=0, le=9007199254740991)] | None
    egress: EgressPolicy
    end_reason: None
    ended_at: None
    expires_at: UtcTimestamp
    gpu: Gpu | None
    hosted: StrictBool | None = None
    id: str
    idle_timeout_seconds: Annotated[StrictInt, Field(ge=0, le=9007199254740991)] | None
    image: str | None
    memory_mib: Annotated[StrictInt, Field(ge=0, le=9007199254740991)]
    name: str | None = None
    ports: list[Annotated[StrictInt, Field(ge=1, le=65535)]]
    provider: Provider
    provider_sandbox_id: str
    region: Region | None
    slug: Slug
    started_at: UtcTimestamp
    status: Literal["running"]
    template_id: str | None = None
    ttl_seconds: Annotated[StrictInt, Field(ge=0, le=9007199254740991)]
    vcpu: Annotated[StrictInt, Field(ge=0, le=9007199254740991)]
    pause_supported: StrictBool | None = None


class SandboxSshRequest(_Model):
    public_key: Annotated[str, Field(min_length=1, max_length=16384)]


class SandboxSshRequestDict(TypedDict, closed=True):
    public_key: Annotated[str, Field(min_length=1, max_length=16384)]


class SecurityDataLocation(_Model):
    detail: str | None
    read_at: UtcTimestamp
    source_changed_at: UtcTimestamp | None
    source_url: str
    codes: list[DataLocation]
    value: str


class SecurityList(_Model):
    detail: str | None
    read_at: UtcTimestamp
    source_changed_at: UtcTimestamp | None
    source_url: str
    value: list[str]


class SecurityText(_Model):
    detail: str | None
    read_at: UtcTimestamp
    source_changed_at: UtcTimestamp | None
    source_url: str
    value: str


class SetAlertSettingsRequest(_Model):
    cpu_percent: Annotated[StrictInt, Field(ge=1, le=100)] | None
    memory_percent: Annotated[StrictInt, Field(ge=1, le=100)] | None
    sustained_minutes: Annotated[StrictInt, Field(ge=1, le=60)]


class SetAlertSettingsRequestDict(TypedDict, closed=True):
    cpu_percent: Annotated[StrictInt, Field(ge=1, le=100)] | None
    memory_percent: Annotated[StrictInt, Field(ge=1, le=100)] | None
    sustained_minutes: Annotated[StrictInt, Field(ge=1, le=60)]


class SetStatsVisibilityRequest(_Model):
    visibility: StatsVisibilityLevel


class SetStatsVisibilityRequestDict(TypedDict, closed=True):
    visibility: StatsVisibilityLevel


class SharedStats(_Model):
    badges: list[Badge]
    busiest_day: StatsDay | None
    days: list[StatsDay]
    energy: Energy
    largest_sandbox: SharedStatsLargestSandbox | None
    level: Annotated[StrictInt, Field(ge=0, le=9007199254740991)]
    level_vcpu_seconds: Annotated[StrictInt, Field(ge=0, le=9007199254740991)]
    longest_run: SharedStatsLongestRun | None
    next_level_vcpu_seconds: Annotated[StrictInt, Field(ge=0, le=9007199254740991)]
    sandbox_count: Annotated[StrictInt, Field(ge=0, le=9007199254740991)]
    streak: SharedStatsStreak
    units: SharedStatsUnits
    vcpu_seconds: Annotated[StrictInt, Field(ge=0, le=9007199254740991)]
    organization: SharedStatsOrganization | None


class SharedStatsLargestSandbox(_Model):
    memory_mib: Annotated[StrictInt, Field(ge=0, le=9007199254740991)]
    provider: Provider
    vcpus: Annotated[StrictInt, Field(ge=0, le=9007199254740991)]


class SharedStatsLongestRun(_Model):
    provider: Provider
    seconds: Annotated[StrictInt, Field(ge=0, le=9007199254740991)]


class SharedStatsOrganization(_Model):
    created_at: UtcTimestamp
    image_url: Annotated[str, Field(min_length=1)] | None
    name: Annotated[str, Field(min_length=1)]
    slug: Annotated[str, Field(min_length=1)] | None


class SharedStatsStreak(_Model):
    current_days: Annotated[StrictInt, Field(ge=0, le=9007199254740991)]
    current_minutes: Annotated[StrictInt, Field(ge=0, le=9007199254740991)]
    longest_days: Annotated[StrictInt, Field(ge=0, le=9007199254740991)]


class SharedStatsUnitKind(_Model):
    provider: Provider | None


class SharedStatsUnits(_Model):
    kinds: list[SharedStatsUnitKind]
    runs: str


class SharedUsage(_Model):
    at: UtcTimestamp
    figures: list[SharedUsageFigure]
    period: UsagePeriod | str
    shared_by: str
    since: UtcTimestamp | None


class SharedUsageFigure(_Model):
    figure: UsageShareFigure | str
    value: Annotated[StrictInt, Field(ge=0, le=9007199254740991)]


class ShortLivedProvidersError(_Model):
    error: Literal["short_lived_providers"]
    message: str


class ShortLivedProvidersErrorProblem(_Model):
    error: Literal["short_lived_providers"]
    message: str
    status: Annotated[StrictInt, Field(ge=-9007199254740991, le=9007199254740991)]
    type: Literal["about:blank"] | str
    detail: str


class Snapshot(_Model):
    created_at: UtcTimestamp
    delete_note: Annotated[str, Field(min_length=1)] | None = None
    file_copy: StrictBool | None = None
    id: str
    provider: Provider
    sandbox_id: str
    size: Annotated[str, Field(min_length=1)]
    status: SnapshotStatus | str
    storage_gb: float | None = None


class SnapshotList(_Model):
    data: list[Snapshot]


class SnapshotSandboxRequest(_Model):
    home_files: tuple[Annotated[str, Field(min_length=1)]]


class SpendLimit(_Model):
    limit_micro_usd: Annotated[StrictInt, Field(ge=0, le=9007199254740991)]
    period: Annotated[SpendLimitPeriod | str, AnyTextFromJson()]


class SpendLimitDict(TypedDict, closed=True):
    limit_micro_usd: Annotated[StrictInt, Field(ge=0, le=9007199254740991)]
    period: SpendLimitPeriod


class SpendLimitReachedError(_Model):
    error: Literal["spend_limit_reached"]
    limit_micro_usd: Annotated[StrictInt, Field(ge=0, le=9007199254740991)]
    message: str
    resets_at: UtcTimestamp | None
    spent_micro_usd: Annotated[StrictInt, Field(ge=0, le=9007199254740991)]


class SpendLimitReachedErrorProblem(_Model):
    error: Literal["spend_limit_reached"]
    limit_micro_usd: Annotated[StrictInt, Field(ge=0, le=9007199254740991)]
    message: str
    resets_at: UtcTimestamp | None
    spent_micro_usd: Annotated[StrictInt, Field(ge=0, le=9007199254740991)]
    status: Annotated[StrictInt, Field(ge=-9007199254740991, le=9007199254740991)]
    type: Literal["about:blank"] | str
    detail: str


class SponsoredCodeRedemption(_Model):
    code: Annotated[str, Field(min_length=1, max_length=64)]


class SponsoredCodeRedemptionDict(TypedDict, closed=True):
    code: Annotated[str, Field(min_length=1, max_length=64)]


class SponsoredGrant(_Model):
    cap_vcpu_seconds: Annotated[StrictInt, Field(ge=0, le=9007199254740991)]
    expires_at: UtcTimestamp
    id: str
    remaining_vcpu_hours: float
    remaining_vcpu_seconds: Annotated[StrictInt, Field(ge=0, le=9007199254740991)]
    vcpu_hours: float


class SponsoredGrantList(_Model):
    data: list[SponsoredGrant]


class SponsoredHoursGrant(_Model):
    code: Annotated[str, Field(min_length=1)]
    expires_at: UtcTimestamp | None
    granted_at: UtcTimestamp
    outcome: Literal["granted", "held"] | str | None = None
    team_ends_at: UtcTimestamp | None = None
    team_organization_id: Annotated[str, Field(min_length=1)] | None = None
    vcpu_hours: float


class SponsorshipApplicationRequest(_Model):
    message: Annotated[str, Field(max_length=2000)]
    name: Annotated[str, Field(max_length=120)]
    program: Literal["hackathon", "startup"]
    website: Annotated[str, Field(max_length=200)]


class SponsorshipApplicationRequestDict(TypedDict, closed=True):
    message: Annotated[str, Field(max_length=2000)]
    name: Annotated[str, Field(max_length=120)]
    program: Literal["hackathon", "startup"]
    website: Annotated[str, Field(max_length=200)]


class StartupApplication(_Model):
    applied_at: UtcTimestamp
    domain: Annotated[str, Field(min_length=1)]
    status: Literal["pending", "approved", "declined", "already_covered"] | str
    reconciled_at: UtcTimestamp | None = None
    website: Annotated[str, Field(min_length=1)]


class StartupApplicationRequest(_Model):
    utm_campaign: Annotated[str, Field(min_length=1, max_length=200)] | None = None
    utm_content: Annotated[str, Field(min_length=1, max_length=200)] | None = None
    utm_medium: Annotated[str, Field(min_length=1, max_length=200)] | None = None
    utm_source: Annotated[str, Field(min_length=1, max_length=200)] | None = None
    utm_term: Annotated[str, Field(min_length=1, max_length=200)] | None = None
    website: Annotated[str, Field(min_length=1, max_length=200)]


class StartupApplicationRequestDict(TypedDict, closed=True):
    utm_campaign: NotRequired[Annotated[str, Field(min_length=1, max_length=200)]]
    utm_content: NotRequired[Annotated[str, Field(min_length=1, max_length=200)]]
    utm_medium: NotRequired[Annotated[str, Field(min_length=1, max_length=200)]]
    utm_source: NotRequired[Annotated[str, Field(min_length=1, max_length=200)]]
    utm_term: NotRequired[Annotated[str, Field(min_length=1, max_length=200)]]
    website: Annotated[str, Field(min_length=1, max_length=200)]


class StartupApplicationRequestOptionsDict(TypedDict, closed=True):
    utm_campaign: NotRequired[Annotated[str, Field(min_length=1, max_length=200)]]
    utm_content: NotRequired[Annotated[str, Field(min_length=1, max_length=200)]]
    utm_medium: NotRequired[Annotated[str, Field(min_length=1, max_length=200)]]
    utm_source: NotRequired[Annotated[str, Field(min_length=1, max_length=200)]]
    utm_term: NotRequired[Annotated[str, Field(min_length=1, max_length=200)]]


class StartupGrant(_Model):
    approved_at: UtcTimestamp
    bonus_cap_micro_usd: Annotated[StrictInt, Field(ge=0, le=9007199254740991)]
    bonus_micro_usd: Annotated[StrictInt, Field(ge=0, le=9007199254740991)]
    domain: Annotated[str, Field(min_length=1)]
    remaining_vcpu_hours: float
    vcpu_hours: float


class Stats(_Model):
    badges: list[Badge]
    busiest_day: StatsDay | None
    days: list[StatsDay]
    energy: Energy
    largest_sandbox: StatsLargestSandbox | None
    level: Annotated[StrictInt, Field(ge=0, le=9007199254740991)]
    level_vcpu_seconds: Annotated[StrictInt, Field(ge=0, le=9007199254740991)]
    longest_run: StatsLongestRun | None
    next_level_vcpu_seconds: Annotated[StrictInt, Field(ge=0, le=9007199254740991)]
    sandbox_count: Annotated[StrictInt, Field(ge=0, le=9007199254740991)]
    streak: SharedStatsStreak
    units: StatsUnits
    vcpu_seconds: Annotated[StrictInt, Field(ge=0, le=9007199254740991)]


class StatsDay(_Model):
    date: str
    sandbox_count: Annotated[StrictInt, Field(ge=0, le=9007199254740991)]


class StatsLargestSandbox(_Model):
    memory_mib: Annotated[StrictInt, Field(ge=0, le=9007199254740991)]
    provider: Provider
    vcpus: Annotated[StrictInt, Field(ge=0, le=9007199254740991)]
    sandbox_id: str


class StatsLongestRun(_Model):
    provider: Provider
    seconds: Annotated[StrictInt, Field(ge=0, le=9007199254740991)]
    sandbox_id: str


class StatsShare(_Model):
    token: Annotated[str, Field(min_length=22, max_length=43)]
    url: str


class StatsUnit(_Model):
    memory_mib: Annotated[StrictInt, Field(ge=0, le=9007199254740991)]
    provider: Provider | None
    run_seconds: Annotated[StrictInt, Field(ge=0, le=9007199254740991)]
    sandbox_id: str
    status: SandboxStatus | str
    vcpu_seconds: Annotated[StrictInt, Field(ge=0, le=9007199254740991)]
    vcpus: Annotated[StrictInt, Field(ge=0, le=9007199254740991)]


class StatsUnitKind(_Model):
    provider: Provider | None
    status: SandboxStatus | str


class StatsUnits(_Model):
    kinds: list[StatsUnitKind]
    runs: str


class StatsVisibility(_Model):
    share: StatsShare | None
    visibility: StatsVisibilityLevel | str


class StopCommandRequest(_Model):
    signal: Literal["SIGHUP", "SIGINT", "SIGKILL", "SIGQUIT", "SIGTERM"] | None = None


class StoppedCommand(_Model):
    command_id: CommandId
    was_running: StrictBool


class StudentGrant(_Model):
    claimed_at: UtcTimestamp
    verified_until: UtcTimestamp


class SubscriptionCheckout(_Model):
    regional_code: Annotated[str, Field(min_length=1)] | None = None
    url: str


class SubscriptionCheckoutRequest(_Model):
    plan: SubscriptionPlan
    preset: Annotated[str, Field(min_length=1)] | None = None
    regional_offer: Literal[True] | None = None


class SubscriptionCheckoutRequestDict(TypedDict, closed=True):
    plan: SubscriptionPlan
    preset: NotRequired[Annotated[str, Field(min_length=1)]]
    regional_offer: NotRequired[Literal[True]]


class SubscriptionCheckoutRequestOptionsDict(TypedDict, closed=True):
    preset: NotRequired[Annotated[str, Field(min_length=1)]]
    regional_offer: NotRequired[Literal[True]]


class Template(_Model):
    builds: list[TemplateBuild]
    created_at: UtcTimestamp
    dockerfile: str | None
    id: str
    image: str | None


class TemplateBuild(_Model):
    created_at: UtcTimestamp
    message: str | None
    provider: Provider
    status: TemplateBuildStatus | str


class TemplateDockerfileSource(_Model):
    dockerfile: Annotated[str, Field(min_length=1, max_length=65536)]


class TemplateDockerfileSourceDict(TypedDict, closed=True):
    dockerfile: Annotated[str, Field(min_length=1, max_length=65536)]


class TemplateImageSource(_Model):
    image: Annotated[str, Field(min_length=1)]


class TemplateImageSourceDict(TypedDict, closed=True):
    image: Annotated[str, Field(min_length=1)]


class TemplateList(_Model):
    data: list[Template]


class ThemeBrandImage(_Model):
    source_url: str
    tile: StrictBool
    url: str


class UnauthorizedError(_Model):
    error: Literal["unauthorized"]
    message: str


class UnauthorizedErrorProblem(_Model):
    error: Literal["unauthorized"]
    message: str
    status: Annotated[StrictInt, Field(ge=-9007199254740991, le=9007199254740991)]
    type: Literal["about:blank"] | str
    detail: str


class UnavailableError(_Model):
    error: Literal["unavailable"]
    message: str


class UnavailableErrorProblem(_Model):
    error: Literal["unavailable"]
    message: str
    status: Annotated[StrictInt, Field(ge=-9007199254740991, le=9007199254740991)]
    type: Literal["about:blank"] | str
    detail: str


class UnhealthyError(_Model):
    checks: HealthChecks
    error: Literal["unhealthy"]
    message: str
    ok: Literal[False]
    version: str


class UnhealthyErrorProblem(_Model):
    checks: HealthChecks
    error: Literal["unhealthy"]
    message: str
    ok: Literal[False]
    version: str
    status: Annotated[StrictInt, Field(ge=-9007199254740991, le=9007199254740991)]
    type: Literal["about:blank"] | str
    detail: str


class UnlistedProvider(_Model):
    favicon: BrandImage | None
    name: str
    provider: Provider
    sizes: list[StandardSize]
    free_vcpuh: StrictBool


class UnsupportedError(_Model):
    error: Literal["unsupported"]
    limit_bytes: Annotated[StrictInt, Field(ge=0, le=9007199254740991)] | None = None
    message: str
    options: list[str]
    provider: Provider | None
    reason: Literal["download_too_large", "output_too_large"] | str | None = None


class UnsupportedErrorProblem(_Model):
    error: Literal["unsupported"]
    limit_bytes: Annotated[StrictInt, Field(ge=0, le=9007199254740991)] | None = None
    message: str
    options: list[str]
    provider: Provider | None
    reason: Literal["download_too_large", "output_too_large"] | str | None = None
    status: Annotated[StrictInt, Field(ge=-9007199254740991, le=9007199254740991)]
    type: Literal["about:blank"] | str
    detail: str


class UpdateKeyRequest(_Model):
    allowed_providers: Annotated[list[Provider], Field(min_length=1)] | None = None
    expires_at: UtcTimestamp | None = None
    max_concurrent_sandboxes: Annotated[StrictInt, Field(ge=1, le=9007199254740991)] | None = None
    max_ttl_seconds: Annotated[StrictInt, Field(ge=1, le=9007199254740991)] | None = None
    spend_limit: SpendLimit | None = None


class UpdateKeyRequestDict(TypedDict, closed=True):
    allowed_providers: NotRequired[Annotated[list[Provider], Field(min_length=1)] | None]
    expires_at: NotRequired[UtcTimestamp | None]
    max_concurrent_sandboxes: NotRequired[Annotated[StrictInt, Field(ge=1, le=9007199254740991)] | None]
    max_ttl_seconds: NotRequired[Annotated[StrictInt, Field(ge=1, le=9007199254740991)] | None]
    spend_limit: NotRequired[SpendLimitDict | None]


class UpdateOAuthAppRequest(_Model):
    name: Annotated[str, Field(min_length=1, max_length=64)] | None = None
    redirect_uris: Annotated[list[str], Field(min_length=1, max_length=10)] | None = None


class UpdateOAuthAppRequestDict(TypedDict, closed=True):
    name: NotRequired[Annotated[str, Field(min_length=1, max_length=64)]]
    redirect_uris: NotRequired[Annotated[list[str], Field(min_length=1, max_length=10)]]


class UploadFinishRequest(_Model):
    key: Annotated[str, Field(min_length=1)]
    path: Annotated[str, Field(min_length=1)]
    upload_id: Annotated[str, Field(min_length=1)]


class UploadFinishRequestDict(TypedDict, closed=True):
    key: Annotated[str, Field(min_length=1)]
    path: Annotated[str, Field(min_length=1)]
    upload_id: Annotated[str, Field(min_length=1)]


class UploadStart(_Model):
    key: Annotated[str, Field(min_length=1)]
    part_bytes: Annotated[StrictInt, Field(ge=-9007199254740991, le=9007199254740991)]
    parts: list[UploadStartPartsItem]
    upload_id: Annotated[str, Field(min_length=1)]


class UploadStartPartsItem(_Model):
    part_number: Annotated[StrictInt, Field(ge=-9007199254740991, le=9007199254740991)]
    url: str


class UploadStartRequest(_Model):
    size_bytes: Annotated[StrictInt, Field(le=9007199254740991)]


class UploadStartRequestDict(TypedDict, closed=True):
    size_bytes: Annotated[StrictInt, Field(le=9007199254740991)]


class UsableKey(_Model):
    allowed_providers: list[Provider] | None
    max_concurrent_sandboxes: Annotated[StrictInt, Field(ge=1, le=9007199254740991)] | None
    max_ttl_seconds: Annotated[StrictInt, Field(ge=1, le=9007199254740991)] | None
    spend_limit: SpendLimit | None
    expires_at: UtcTimestamp | None
    id: str
    name: str


class UsableKeyList(_Model):
    create_without_key: StrictBool
    data: list[UsableKey]


class Usage(_Model):
    data: list[UsageDay]
    sandbox_count: Annotated[StrictInt, Field(ge=0, le=9007199254740991)]


class UsageDay(_Model):
    api_key_id: str | None
    covered_micro_usd: Annotated[StrictInt, Field(ge=0, le=9007199254740991)] | None = None
    date: str
    estimated_micro_usd: Annotated[StrictInt, Field(ge=0, le=9007199254740991)]
    gpu_seconds: Annotated[StrictInt, Field(ge=0, le=9007199254740991)]
    memory_gib_seconds: Annotated[StrictInt, Field(ge=0, le=9007199254740991)]
    provider: Provider
    sandbox_count: Annotated[StrictInt, Field(ge=0, le=9007199254740991)]
    sandbox_seconds: Annotated[StrictInt, Field(ge=0, le=9007199254740991)]
    vcpu_seconds: Annotated[StrictInt, Field(ge=0, le=9007199254740991)]


class UsageHistory(_Model):
    data: list[UsageHour]


class UsageHour(_Model):
    api_key_id: str | None
    hour: UtcTimestamp
    sandboxes_started: Annotated[StrictInt, Field(ge=0, le=9007199254740991)]
    spend_micro_usd: Annotated[StrictInt, Field(ge=0, le=9007199254740991)]
    vcpu_seconds: Annotated[StrictInt, Field(ge=0, le=9007199254740991)]


class UsageShare(_Model):
    id: str
    image_url: str
    token: Annotated[str, Field(min_length=22, max_length=43)]
    url: str
    usage: SharedUsage


class UsageShareList(_Model):
    data: list[UsageShare]


class UsageTotal(_Model):
    estimated_micro_usd: Annotated[StrictInt, Field(ge=0, le=9007199254740991)]
    gpu_seconds: Annotated[StrictInt, Field(ge=0, le=9007199254740991)]
    memory_gib_seconds: Annotated[StrictInt, Field(ge=0, le=9007199254740991)]
    period: UsagePeriod | str
    sandbox_count: Annotated[StrictInt, Field(ge=0, le=9007199254740991)]
    sandbox_seconds: Annotated[StrictInt, Field(ge=0, le=9007199254740991)]
    since: UtcTimestamp | None
    vcpu_seconds: Annotated[StrictInt, Field(ge=0, le=9007199254740991)]


class UsageTotals(_Model):
    at: UtcTimestamp
    data: list[UsageTotal]


class VendorIncident(_Model):
    id: Annotated[str, Field(min_length=1)]
    impact: IncidentImpact | str
    resolved_at: UtcTimestamp | None
    started_at: UtcTimestamp
    title: Annotated[str, Field(min_length=1)]
    url: Annotated[str, Field(min_length=1)]


class VendorIncidentRead(_Model):
    data: list[VendorIncident]
    read_at: UtcTimestamp
    source_url: Annotated[str, Field(min_length=1)]
    status: FeedStatus | str


class Webhook(_Model):
    created_at: UtcTimestamp
    events: list[Literal["sandbox.running", "sandbox.destroyed", "sandbox.create_failed", "sandbox.paused", "sandbox.resumed"] | str]
    url: str
    last_failure: WebhookFailure | None = None


class WebhookEvent(_Model):
    created_at: UtcTimestamp
    data: Sandbox
    id: str
    type: Literal["sandbox.running", "sandbox.destroyed", "sandbox.create_failed", "sandbox.paused", "sandbox.resumed"] | Annotated[str, Field(min_length=1)]


class WebhookFailure(_Model):
    at: UtcTimestamp
    event_id: str
    status: Annotated[StrictInt, Field(ge=-9007199254740991, le=9007199254740991)] | None


class WebhookRequest(_Model):
    events: list[Literal["sandbox.running", "sandbox.destroyed", "sandbox.create_failed", "sandbox.paused", "sandbox.resumed"]] | None = None
    url: str


class WebhookRequestDict(TypedDict, closed=True):
    events: NotRequired[list[Literal["sandbox.running", "sandbox.destroyed", "sandbox.create_failed", "sandbox.paused", "sandbox.resumed"]]]
    url: str


class WebhookRequestOptionsDict(TypedDict, closed=True):
    events: NotRequired[list[Literal["sandbox.running", "sandbox.destroyed", "sandbox.create_failed", "sandbox.paused", "sandbox.resumed"]]]


ActivityAction = Annotated[str, Field(min_length=1)]


ActivityEvent = Annotated[ActivityEventFailed | ActivityEventSucceeded, Field(discriminator="outcome")]


ActivityOutcome = Literal["failed", "succeeded"]


AgentStage = Literal["machine_starting", "installing", "agent_starting", "ready"]


AgentStatus = Literal["failed", "renewing", "running", "setup", "starting", "stopped"]


AmbassadorProgram = Literal["github_star", "github_campus_expert", "cncf_ambassador", "capy_ambassador", "microsoft_mvp", "ibm_champion", "mongodb_champion", "aws_hero", "aws_community_builder", "oracle_ace", "google_developer_expert", "salesforce_mvp", "friends_of_figma_leader", "slack_community_leader", "canva_verified_expert", "asana_ambassador", "docker_captain", "atlassian_champion", "hubspot_community_champion", "microsoft_student_ambassador", "aws_student_builder_group_leader", "other"]


AmbassadorProgram_1 = Literal["github_star", "github_campus_expert", "cncf_ambassador", "capy_ambassador", "microsoft_mvp", "ibm_champion", "mongodb_champion", "aws_hero", "aws_community_builder", "oracle_ace", "google_developer_expert", "salesforce_mvp", "friends_of_figma_leader", "slack_community_leader", "canva_verified_expert", "asana_ambassador", "docker_captain", "atlassian_champion", "hubspot_community_champion", "microsoft_student_ambassador", "aws_student_builder_group_leader", "other"]


AmbassadorProofType = Literal["github", "cncf_roster", "manual", "proof_link"]


AmbassadorStatus = Literal["pending", "approved", "declined", "expired"]


ApiError = Annotated[BodyTooLargeError | ConcurrencyLimitReachedError | ConflictError | CredentialRejectedError | ForbiddenError | HostedSlotAvailableError | InsufficientCreditError | InvalidRequestError | NoHostedAgentSlotError | NoProviderAvailableError | NotFoundError | ProviderError | RateLimitedError | ReverificationRequiredError | RoleGrantUnconfiguredError | ShortLivedProvidersError | SpendLimitReachedError | UnauthorizedError | UnavailableError | UnhealthyError | UnsupportedError, Field(discriminator="error")]


ArchitecturePick = Literal["x64", "arm64"]


AutoTopUpLimit = Annotated[AutoTopUpLimitCount | AutoTopUpLimitAmount, Field(discriminator="kind")]


AutoTopUpLimitDict = Annotated[AutoTopUpLimitCountDict | AutoTopUpLimitAmountDict, Field(discriminator="kind")]


CiJob = Annotated[CiJobQueued | CiJobInProgress | CiJobCompleted, Field(discriminator="status")]


CiJobConclusion = Annotated[str, Field(min_length=1)]


CiLane = Literal["ready", "limited", "failing", "down"]


CommandId = str


CreateFailureReason = Literal["capacity", "offline", "quota", "rejected", "server_error", "timeout"]


CreateTemplateRequest = TemplateImageSource | TemplateDockerfileSource


CreateTemplateRequestDict = TemplateImageSourceDict | TemplateDockerfileSourceDict


CredentialChoicesRequest = dict[str, Annotated[str, Field(min_length=1)]]


CredentialChoicesRequestDict = dict[str, Annotated[str, Field(min_length=1)]]


CredentialFields = dict[str, Annotated[str, Field(min_length=1)]]


CredentialFieldsDict = dict[str, Annotated[str, Field(min_length=1)]]


DataLocation = Annotated[str, Field(min_length=1)]


DeviceSignInState = Annotated[DeviceSignInStatePending | DeviceSignInStateChoose | DeviceSignInStateLinked, Field(discriminator="state")]


DiskPriceKind = Literal["priced", "included", "unpublished"]


EgressMode = Annotated[str, Field(min_length=1)]


EgressPolicy = Annotated[EgressPolicyAllowAll | EgressPolicyDenyAll | EgressPolicyAllowlist, Field(discriminator="mode")]


EgressPolicyDict = Annotated[EgressPolicyAllowAllDict | EgressPolicyDenyAllDict | EgressPolicyAllowlistDict, Field(discriminator="mode")]


EstimatePayer = Literal["own", "vcpu_hours", "credits"]


ExecEvent = Annotated[ExecEventStdout | ExecEventStderr | ExecEventExit | ExecEventError, Field(discriminator="type")]


ExecEventEncoded = str


FeedStatus = Literal["degraded", "down", "operational", "unknown"]


FileEntryType = Literal["directory", "file", "other", "symlink"]


GpuType = Annotated[str, Field(min_length=1)]


HostedAgentInterval = Literal["month", "year"]


IncidentImpact = Literal["none", "minor", "major", "critical", "maintenance"]


Key = Annotated[KeyApi | KeyManagement | KeyPerson, Field(discriminator="kind")]


LiveCheckOutcome = Literal["passed", "failed", "not_offered"]


LiveSandboxStatus = Literal["creating", "destroying", "paused", "running"]


NoBenchmarkReason = Literal["coming_soon", "account_dormant", "not_linux", "no_run_yet"]


OpenSourceClaim = Literal["unclaimed", "this_organization", "another_organization"]


OperatingSystem = Annotated[str, Field(min_length=1)]


OperatingSystemPick = Literal["linux", "windows", "macos"]


OperatingSystemPick_1 = Literal["linux", "windows", "macos"]


Plan = Literal["free", "pro", "enterprise"]


PlanBiller = Literal["stripe"]


PlanSource = Literal["stripe", "open_source", "student"]


PricedRegion = Literal["asia", "eu", "sa", "us"]


PricedSlug = Annotated[str, Field(min_length=1)]


ProInterval = Literal["day", "month", "week", "year"]


ProcessStatus = Literal["exited", "lost", "running"]


Provider = Annotated[str, Field(min_length=1)]


ProviderCatalogEntry = Annotated[ProviderCatalogEntryMeasured | ProviderCatalogEntryNotMeasured, Field(discriminator="measurement")]


ProviderCatalogEntry_1 = Annotated[ProviderCatalogEntry_1Measured | ProviderCatalogEntry_1NotMeasured, Field(discriminator="measurement")]


ProviderSort = Literal["price", "latency", "uptime"]


ProviderStatus = Literal["degraded", "down", "operational", "unknown"]


Provider_1 = Annotated[str, Field(min_length=1)]


Provider_2 = Annotated[str, Field(min_length=1)]


RateCardBasis = Literal["usage", "monthly_plan"]


Region = Annotated[str, Field(min_length=1)]


RelayMessage = RelayPresence | RelayAck | RelayExit


RouteRefusal = Literal["key", "plan", "region", "size"]


RouteSort = Literal["cheapest", "fastest", "most-reliable"]


Sandbox = Annotated[SandboxCreating | SandboxRunning | SandboxPaused | SandboxDestroying | SandboxDestroyed | SandboxFailed, Field(discriminator="status")]


SandboxPayer = Literal["own", "vcpu_hours", "credits", "plan"]


SandboxStatus = Literal["creating", "destroyed", "destroying", "failed", "paused", "running"]


Slug = Annotated[str, Field(min_length=1)]


SnapshotStatus = Literal["pending", "ready"]


SortOrder = Literal["asc", "desc"]


SpendLimitPeriod = Literal["day", "month", "total", "week"]


StandardSize = Annotated[str, Field(min_length=1)]


StatsVisibilityLevel = Literal["public", "unlisted", "private"]


SubscriptionPlan = Literal["pro", "enterprise"]


TemplateBuildStatus = Literal["building", "deleting", "failed", "ready"]


UsagePeriod = Literal["day", "month", "total", "week"]


UsageShareFigure = Literal["sandbox_count", "sandbox_seconds", "vcpu_seconds", "memory_gib_seconds", "gpu_seconds", "estimated_micro_usd"]


ActivitySummaryDay = ActivitySummaryProvidersItemDaysItem
ActivitySummaryProvider = ActivitySummaryProvidersItem
AgentSetupStepKind = Literal["done", "working", "question", "note", "warning", "error"]
KeyPersonSpend = KeyManagementSpend
PaidPlan = SubscriptionPlan
ProviderBoardEntryCreateLatencyMs = ProviderCatalogEntryCreateLatencyMs
ProviderBoardEntryUptime = ProviderCatalogEntryUptime
StatsStreak = SharedStatsStreak


CreateSandboxRequest.model_rebuild()


_Response = TypeVar("_Response")


class Operation(NamedTuple, Generic[_Response]):
    method: str
    path: str
    request: Any
    response: Any
    read_seconds: float | None = FETCH_LIMIT_SECONDS


ADD_PROVIDER_CREDENTIAL: Operation[ProviderCredential] = Operation("POST", "/api/v1/credentials/{provider}", CredentialFields, ProviderCredential, None)
ANSWER_AGENT_SETUP: Operation[AgentSetup] = Operation("POST", "/api/v1/agents/{agent_id}/setup", AgentSetupRequest, AgentSetup, None)
APPLY_FOR_SPONSORSHIP: Operation[None] = Operation("POST", "/api/v1/sponsorship-applications", SponsorshipApplicationRequest, None)
APPLY_FOR_STARTUPS: Operation[StartupApplication] = Operation("POST", "/api/v1/billing/startup", StartupApplicationRequest, StartupApplication)
BUY_CREDITS: Operation[CreditCheckout] = Operation("POST", "/api/v1/billing/credits", CreditPurchaseRequest, CreditCheckout)
CANCEL_PIPELINE_RUN: Operation[PipelineRunSummary] = Operation("POST", "/api/v1/pipelines/runs/{run_id}/cancel", None, PipelineRunSummary)
CHOOSE_DEVICE_SIGN_IN_POOL: Operation[ProviderCredential] = Operation("POST", "/api/v1/credentials/{provider}/device-sign-in/choose", DeviceSignInPick, ProviderCredential)
CLAIM_ACCOUNTLESS: Operation[ClaimedOrganization] = Operation("POST", "/api/v1/accountless/claim", ClaimAccountlessRequest, ClaimedOrganization)
CLAIM_AMBASSADOR: Operation[AmbassadorGrant] = Operation("POST", "/api/v1/billing/ambassador", AmbassadorClaimRequest, AmbassadorGrant)
CLAIM_OPEN_SOURCE: Operation[OpenSourceGrant] = Operation("POST", "/api/v1/billing/open-source", OpenSourceClaimRequest, OpenSourceGrant)
CLAIM_STUDENT: Operation[StudentGrant] = Operation("POST", "/api/v1/billing/student", None, StudentGrant)
COMPLETE_ACCOUNTLESS: Operation[ClaimedOrganization] = Operation("POST", "/api/v1/accountless/complete", None, ClaimedOrganization)
COMPLETE_REDIRECT_SIGN_IN: Operation[ProviderCredential] = Operation("POST", "/api/v1/credentials/{provider}/redirect-sign-in/complete", RedirectSignInAnswer, ProviderCredential, None)
CONNECT_GITLAB_PROJECT: Operation[GitlabProject] = Operation("POST", "/api/v1/pipelines/gitlab/projects", ConnectGitlabProjectRequest, GitlabProject)
CREATE_AGENT: Operation[Agent] = Operation("POST", "/api/v1/agents", CreateAgentRequest, Agent, None)
CREATE_KEY: Operation[CreatedKey] = Operation("POST", "/api/v1/keys", CreateKeyRequest, CreatedKey)
CREATE_O_AUTH_APP: Operation[OAuthApp] = Operation("POST", "/api/v1/oauth-apps", CreateOAuthAppRequest, OAuthApp)
CREATE_SANDBOX: Operation[Sandbox] = Operation("POST", "/api/v1/sandboxes", CreateSandboxRequest, Sandbox, None)
CREATE_TEMPLATE: Operation[Template] = Operation("POST", "/api/v1/templates", CreateTemplateRequest, Template)
CREATE_USAGE_SHARE: Operation[UsageShare] = Operation("POST", "/api/v1/usage/shares", CreateUsageShareRequest, UsageShare)
DELETE_AGENT: Operation[None] = Operation("DELETE", "/api/v1/agents/{agent_id}", None, None, None)
DELETE_FILE: Operation[FileEntry] = Operation("DELETE", "/api/v1/sandboxes/{sandbox_id}/files/content", None, FileEntry, None)
DELETE_ONE_PROVIDER_CREDENTIAL: Operation[None] = Operation("DELETE", "/api/v1/credentials/{provider}/{id}", None, None)
DELETE_O_AUTH_APP: Operation[None] = Operation("DELETE", "/api/v1/oauth-apps/{client_id}", None, None)
DELETE_PROVIDER_CREDENTIAL: Operation[None] = Operation("DELETE", "/api/v1/credentials/{provider}", None, None)
DELETE_SNAPSHOT: Operation[Snapshot] = Operation("DELETE", "/api/v1/snapshots/{snapshot_id}", None, Snapshot, None)
DELETE_TEMPLATE: Operation[Template] = Operation("DELETE", "/api/v1/templates/{template_id}", None, Template, None)
DELETE_WEBHOOK: Operation[None] = Operation("DELETE", "/api/v1/webhook", None, None)
DESTROY_SANDBOX: Operation[Sandbox] = Operation("DELETE", "/api/v1/sandboxes/{sandbox_id}", None, Sandbox, None)
DETACH_EXEC_SANDBOX: Operation[DetachedExec] = Operation("POST", "/api/v1/sandboxes/{sandbox_id}/exec/detached", DetachedExecRequest, DetachedExec, None)
DISCONNECT_GITLAB_PROJECT: Operation[None] = Operation("DELETE", "/api/v1/pipelines/gitlab/projects/{project_id}", None, None)
DOWNLOAD_DIRECTORY: Operation[None] = Operation("GET", "/api/v1/sandboxes/{sandbox_id}/directories/content", None, None, None)
DOWNLOAD_FILE: Operation[None] = Operation("GET", "/api/v1/sandboxes/{sandbox_id}/files/content", None, None, None)
ESTIMATE_COST: Operation[EstimateList] = Operation("POST", "/api/v1/estimates", EstimateRequest, EstimateList)
ESTIMATE_MONTHLY_COST: Operation[MonthlyCostList] = Operation("GET", "/api/v1/pricing/monthly", None, MonthlyCostList)
EXEC_SANDBOX: Operation[ExecResult] = Operation("POST", "/api/v1/sandboxes/{sandbox_id}/exec", ExecSandboxRequest, ExecResult, None)
EXTEND_SANDBOX: Operation[Sandbox] = Operation("POST", "/api/v1/sandboxes/{sandbox_id}/extend", ExtendSandboxRequest, Sandbox, None)
FINISH_UPLOAD: Operation[FileEntry] = Operation("POST", "/api/v1/sandboxes/{sandbox_id}/uploads/finish", UploadFinishRequest, FileEntry, None)
GET_ACTIVITY_SUMMARY: Operation[ActivitySummary] = Operation("GET", "/api/v1/activity/summary", None, ActivitySummary)
GET_AGENT: Operation[Agent] = Operation("GET", "/api/v1/agents/{agent_id}", None, Agent)
GET_AGENT_LOGS: Operation[AgentLogs] = Operation("GET", "/api/v1/agents/{agent_id}/logs", None, AgentLogs, None)
GET_AGENT_SETUP: Operation[AgentSetup] = Operation("GET", "/api/v1/agents/{agent_id}/setup", None, AgentSetup, None)
GET_ALERT_SETTINGS: Operation[AlertSettings] = Operation("GET", "/api/v1/alerts", None, AlertSettings)
GET_AMBASSADOR: Operation[AmbassadorState] = Operation("GET", "/api/v1/billing/ambassador", None, AmbassadorState)
GET_AWS_ROLE_GRANT: Operation[AwsRoleGrant] = Operation("GET", "/api/v1/credentials/aws/role-grant", None, AwsRoleGrant)
GET_AZURE_ROLE_GRANT: Operation[AzureRoleGrant] = Operation("GET", "/api/v1/credentials/azure/role-grant", None, AzureRoleGrant)
GET_BALANCE: Operation[Balance] = Operation("GET", "/api/v1/billing/balance", None, Balance)
GET_BILLING: Operation[Billing] = Operation("GET", "/api/v1/billing", None, Billing)
GET_CI_JOB: Operation[CiJob] = Operation("GET", "/api/v1/ci/jobs/{job_id}", None, CiJob)
GET_FILE_DETAILS: Operation[FileDetails] = Operation("GET", "/api/v1/sandboxes/{sandbox_id}/files/details", None, FileDetails, None)
GET_GOOGLE_ROLE_GRANT: Operation[GoogleRoleGrant] = Operation("GET", "/api/v1/credentials/google/role-grant", None, GoogleRoleGrant)
GET_HACKATHON_LEADERBOARD: Operation[HackathonBoard] = Operation("GET", "/api/v1/leaderboard/hackathons/{slug}", None, HackathonBoard)
GET_HOSTNAME: Operation[Hostname] = Operation("GET", "/api/v1/sandboxes/{sandbox_id}/hostname", None, Hostname)
GET_KEY: Operation[Key] = Operation("GET", "/api/v1/keys/{key_id}", None, Key)
GET_LEADERBOARD: Operation[Leaderboard] = Operation("GET", "/api/v1/leaderboard", None, Leaderboard)
GET_LEADERBOARD_FULL: Operation[FullLeaderboard] = Operation("GET", "/api/v1/leaderboard/full", None, FullLeaderboard)
GET_LIVE_USAGE: Operation[LiveUsage] = Operation("GET", "/api/v1/usage/live", None, LiveUsage)
GET_OFFER: Operation[Offer] = Operation("GET", "/api/v1/offer", None, Offer)
GET_O_AUTH_APP: Operation[OAuthApp] = Operation("GET", "/api/v1/oauth-apps/{client_id}", None, OAuthApp)
GET_PIPELINE_RUN: Operation[PipelineRun] = Operation("GET", "/api/v1/pipelines/runs/{run_id}", None, PipelineRun)
GET_PORT_PREVIEW: Operation[PortPreview] = Operation("GET", "/api/v1/sandboxes/{sandbox_id}/ports/{port}", None, PortPreview, None)
GET_PRICING: Operation[Pricing] = Operation("GET", "/api/v1/pricing", None, Pricing)
GET_PROCESS: Operation[Process] = Operation("GET", "/api/v1/sandboxes/{sandbox_id}/processes/{process_id}", None, Process)
GET_PROVIDER: Operation[ProviderBoardEntry] = Operation("GET", "/api/v1/providers/{provider}", None, ProviderBoardEntry)
GET_PROVIDER_UPTIME_HISTORY: Operation[ProviderUptimeHistory] = Operation("GET", "/api/v1/providers/{provider}/uptime-history", None, ProviderUptimeHistory)
GET_SANDBOX: Operation[Sandbox] = Operation("GET", "/api/v1/sandboxes/{sandbox_id}", None, Sandbox)
GET_SANDBOX_EGRESS: Operation[SandboxEgress] = Operation("GET", "/api/v1/sandboxes/{sandbox_id}/egress", None, SandboxEgress)
GET_SANDBOX_REUSE: Operation[SandboxReuse] = Operation("GET", "/api/v1/sandboxes/{sandbox_id}/reuse", None, SandboxReuse)
GET_SHARED_STATS: Operation[SharedStats] = Operation("GET", "/api/v1/shared-stats/{token}", None, SharedStats)
GET_SHARED_USAGE: Operation[SharedUsage] = Operation("GET", "/api/v1/shared-usage/{token}", None, SharedUsage)
GET_SNAPSHOT: Operation[Snapshot] = Operation("GET", "/api/v1/snapshots/{snapshot_id}", None, Snapshot, None)
GET_STATS: Operation[Stats] = Operation("GET", "/api/v1/stats", None, Stats)
GET_STATS_UNIT: Operation[StatsUnit] = Operation("GET", "/api/v1/stats/units/{position}", None, StatsUnit)
GET_STATS_VISIBILITY: Operation[StatsVisibility] = Operation("GET", "/api/v1/stats/visibility", None, StatsVisibility)
GET_TEMPLATE: Operation[Template] = Operation("GET", "/api/v1/templates/{template_id}", None, Template)
GET_USAGE: Operation[Usage] = Operation("GET", "/api/v1/usage", None, Usage)
GET_USAGE_HISTORY: Operation[UsageHistory] = Operation("GET", "/api/v1/usage/history", None, UsageHistory)
GET_USAGE_TOTALS: Operation[UsageTotals] = Operation("GET", "/api/v1/usage/totals", None, UsageTotals)
GET_WEBHOOK: Operation[Webhook] = Operation("GET", "/api/v1/webhook", None, Webhook)
HEALTH: Operation[Health] = Operation("GET", "/api/health", None, Health)
ISSUE_ATTACH_TICKET: Operation[AttachTicket] = Operation("POST", "/api/v1/sandboxes/{sandbox_id}/processes/{process_id}/attach", None, AttachTicket)
KEEP_SANDBOX_ALIVE: Operation[KeptAliveSandbox] = Operation("POST", "/api/v1/sandboxes/{sandbox_id}/keep-alive", None, KeptAliveSandbox, None)
LIST_ACTIVITY: Operation[ActivityList] = Operation("GET", "/api/v1/activity", None, ActivityList)
LIST_AGENTS: Operation[AgentList] = Operation("GET", "/api/v1/agents", None, AgentList)
LIST_AGENT_PRESETS: Operation[AgentPresetList] = Operation("GET", "/api/v1/agent-presets", None, AgentPresetList)
LIST_BENCHMARK_HISTORY: Operation[BenchmarkHistory] = Operation("GET", "/api/v1/benchmark-history", None, BenchmarkHistory)
LIST_CATALOG: Operation[ProviderCatalog] = Operation("GET", "/api/v1/catalog", None, ProviderCatalog)
LIST_CI_ACCOUNTS: Operation[CiAccountList] = Operation("GET", "/api/v1/ci/accounts", None, CiAccountList)
LIST_CI_INSTALLATIONS: Operation[CiInstallationList] = Operation("GET", "/api/v1/ci/installations", None, CiInstallationList)
LIST_CI_JOBS: Operation[CiJobList] = Operation("GET", "/api/v1/ci/jobs", None, CiJobList)
LIST_CI_PROVIDERS: Operation[CiProviderList] = Operation("GET", "/api/v1/ci/providers", None, CiProviderList)
LIST_CREDENTIAL_CHOICES: Operation[CredentialChoices] = Operation("POST", "/api/v1/credentials/{provider}/fields/{field}/choices", CredentialChoicesRequest, CredentialChoices, None)
LIST_FILES: Operation[FileList] = Operation("GET", "/api/v1/sandboxes/{sandbox_id}/files", None, FileList, None)
LIST_GITHUB_INSTALLATIONS: Operation[GithubInstallationList] = Operation("GET", "/api/v1/pipelines/github/installations", None, GithubInstallationList)
LIST_GITLAB_PROJECTS: Operation[GitlabProjectList] = Operation("GET", "/api/v1/pipelines/gitlab/projects", None, GitlabProjectList)
LIST_KEYS: Operation[KeyList] = Operation("GET", "/api/v1/keys", None, KeyList)
LIST_OPEN_SOURCE_REPOSITORIES: Operation[OpenSourceRepositoryList] = Operation("GET", "/api/v1/billing/open-source/repositories", None, OpenSourceRepositoryList)
LIST_O_AUTH_APPS: Operation[OAuthAppList] = Operation("GET", "/api/v1/oauth-apps", None, OAuthAppList)
LIST_PIPELINE_RUNS: Operation[PipelineRunList] = Operation("GET", "/api/v1/pipelines/runs", None, PipelineRunList)
LIST_PROVIDERS: Operation[ProviderBoard] = Operation("GET", "/api/v1/providers", None, ProviderBoard)
LIST_PROVIDER_CREDENTIALS: Operation[ProviderCredentialList] = Operation("GET", "/api/v1/credentials", None, ProviderCredentialList)
LIST_SANDBOXES: Operation[SandboxList] = Operation("GET", "/api/v1/sandboxes", None, SandboxList)
LIST_SANDBOX_SNAPSHOTS: Operation[BoxSnapshotList] = Operation("GET", "/api/v1/sandboxes/{sandbox_id}/monitor/history", None, BoxSnapshotList)
LIST_SNAPSHOTS: Operation[SnapshotList] = Operation("GET", "/api/v1/snapshots", None, SnapshotList, None)
LIST_SPONSORED_GRANTS: Operation[SponsoredGrantList] = Operation("GET", "/api/v1/sponsored-grants", None, SponsoredGrantList)
LIST_TEMPLATES: Operation[TemplateList] = Operation("GET", "/api/v1/templates", None, TemplateList)
LIST_USABLE_KEYS: Operation[UsableKeyList] = Operation("GET", "/api/v1/usable-keys", None, UsableKeyList)
LIST_USAGE_SHARES: Operation[UsageShareList] = Operation("GET", "/api/v1/usage/shares", None, UsageShareList)
MONITOR_SANDBOX: Operation[BoxMonitor] = Operation("GET", "/api/v1/sandboxes/{sandbox_id}/monitor", None, BoxMonitor, None)
OPEN_AGENT_SESSION: Operation[Process] = Operation("POST", "/api/v1/agents/{agent_id}/session", AgentSessionRequest, Process, None)
OPEN_AGENT_SSH: Operation[Process] = Operation("POST", "/api/v1/agents/{agent_id}/ssh", AgentSshRequest, Process, None)
OPEN_AGENT_WEB: Operation[AgentWebLink] = Operation("POST", "/api/v1/agents/{agent_id}/web", None, AgentWebLink, None)
OPEN_BILLING_PORTAL: Operation[BillingPortalSession] = Operation("POST", "/api/v1/billing/portal", None, BillingPortalSession)
OPEN_SANDBOX_SSH: Operation[Process] = Operation("POST", "/api/v1/sandboxes/{sandbox_id}/ssh", SandboxSshRequest, Process, None)
PAUSE_SANDBOX: Operation[Sandbox] = Operation("POST", "/api/v1/sandboxes/{sandbox_id}/pause", None, Sandbox, None)
POLL_DEVICE_SIGN_IN: Operation[DeviceSignInState] = Operation("POST", "/api/v1/credentials/{provider}/device-sign-in/poll", DeviceSignInPoll, DeviceSignInState)
PREVIEW_ROUTE: Operation[RoutePreview] = Operation("GET", "/api/v1/route-preview", None, RoutePreview)
PROVISION_ACCOUNTLESS: Operation[AccountlessTrial] = Operation("POST", "/api/v1/accountless", ProvisionAccountlessRequest, AccountlessTrial)
REDEEM_SPONSORED_CODE: Operation[SponsoredHoursGrant] = Operation("POST", "/api/v1/billing/sponsored-codes", SponsoredCodeRedemption, SponsoredHoursGrant)
REPORT_PROBLEM: Operation[ProblemReportReceipt] = Operation("POST", "/api/v1/problem-reports", ProblemReportRequest, ProblemReportReceipt)
RERUN_PIPELINE_RUN: Operation[PipelineRunSummary] = Operation("POST", "/api/v1/pipelines/runs/{run_id}/rerun", None, PipelineRunSummary)
RESTART_AGENT: Operation[Agent] = Operation("POST", "/api/v1/agents/{agent_id}/restart", None, Agent, None)
RESUME_SANDBOX: Operation[Sandbox] = Operation("POST", "/api/v1/sandboxes/{sandbox_id}/resume", None, Sandbox, None)
REVOKE_KEY: Operation[Key] = Operation("DELETE", "/api/v1/keys/{key_id}", None, Key)
REVOKE_USAGE_SHARE: Operation[None] = Operation("DELETE", "/api/v1/usage/shares/{share_id}", None, None)
SET_ALERT_SETTINGS: Operation[AlertSettings] = Operation("PUT", "/api/v1/alerts", SetAlertSettingsRequest, AlertSettings)
SET_AUTO_TOP_UP: Operation[AutoTopUpChange] = Operation("PUT", "/api/v1/billing/auto-top-up", AutoTopUpRequest, AutoTopUpChange)
SET_HOSTNAME: Operation[Hostname] = Operation("PUT", "/api/v1/sandboxes/{sandbox_id}/hostname", HostnameRequest, Hostname, None)
SET_PROVIDER_CREDENTIAL: Operation[ProviderCredential] = Operation("PUT", "/api/v1/credentials/{provider}", CredentialFields, ProviderCredential, None)
SET_STATS_VISIBILITY: Operation[StatsVisibility] = Operation("PUT", "/api/v1/stats/visibility", SetStatsVisibilityRequest, StatsVisibility)
SET_WEBHOOK: Operation[CreatedWebhook] = Operation("PUT", "/api/v1/webhook", WebhookRequest, CreatedWebhook)
SHUFFLE_HOSTNAME: Operation[HostnameDraw] = Operation("POST", "/api/v1/sandboxes/{sandbox_id}/hostname/shuffle", None, HostnameDraw)
SIGN_IN_AGENT_WEB: Operation[AgentWebLink] = Operation("POST", "/api/v1/agents/{agent_id}/web/sign-in", AgentWebSignInRequest, AgentWebLink, None)
SNAPSHOT_SANDBOX: Operation[Snapshot] = Operation("POST", "/api/v1/sandboxes/{sandbox_id}/snapshot", None, Snapshot, None)
START_AGENT: Operation[Agent] = Operation("POST", "/api/v1/agents/{agent_id}/start", None, Agent, None)
START_DEVICE_SIGN_IN: Operation[DeviceSignIn] = Operation("POST", "/api/v1/credentials/{provider}/device-sign-in", None, DeviceSignIn)
START_HOSTED_AGENT: Operation[HostedAgentCheckout] = Operation("POST", "/api/v1/billing/hosted-agents", HostedAgentCheckoutRequest, HostedAgentCheckout)
START_PROCESS: Operation[Process] = Operation("POST", "/api/v1/sandboxes/{sandbox_id}/processes", ProcessRequest, Process, None)
START_REDIRECT_SIGN_IN: Operation[RedirectSignIn] = Operation("POST", "/api/v1/credentials/{provider}/redirect-sign-in", None, RedirectSignIn)
START_SUBSCRIPTION: Operation[SubscriptionCheckout] = Operation("POST", "/api/v1/billing/subscription", SubscriptionCheckoutRequest, SubscriptionCheckout)
START_UPLOAD: Operation[UploadStart] = Operation("POST", "/api/v1/sandboxes/{sandbox_id}/uploads", UploadStartRequest, UploadStart, None)
STOP_AGENT: Operation[Agent] = Operation("POST", "/api/v1/agents/{agent_id}/stop", None, Agent, None)
STOP_AUTO_TOP_UP: Operation[AutoTopUp] = Operation("DELETE", "/api/v1/billing/auto-top-up", None, AutoTopUp)
STOP_COMMAND: Operation[StoppedCommand] = Operation("POST", "/api/v1/sandboxes/{sandbox_id}/commands/{command_id}/stop", None, StoppedCommand, None)
STREAM_EXEC_SANDBOX: Operation[None] = Operation("POST", "/api/v1/sandboxes/{sandbox_id}/exec/stream", ExecRequest, None, None)
UNLINK_CI_INSTALLATION: Operation[None] = Operation("DELETE", "/api/v1/ci/installations/{installation_id}", None, None)
UNLINK_GITHUB_INSTALLATION: Operation[None] = Operation("DELETE", "/api/v1/pipelines/github/installations/{installation_id}", None, None)
UPDATE_KEY: Operation[Key] = Operation("PATCH", "/api/v1/keys/{key_id}", UpdateKeyRequest, Key)
UPDATE_O_AUTH_APP: Operation[OAuthApp] = Operation("PATCH", "/api/v1/oauth-apps/{client_id}", UpdateOAuthAppRequest, OAuthApp)
UPLOAD_DIRECTORY: Operation[FileEntry] = Operation("PUT", "/api/v1/sandboxes/{sandbox_id}/directories/content", None, FileEntry, None)
UPLOAD_FILE: Operation[FileEntry] = Operation("PUT", "/api/v1/sandboxes/{sandbox_id}/files/content", None, FileEntry, None)


__all__ = [
    "ACTIVITY_ACTIONS",
    "CI_JOB_CONCLUSIONS",
    "DATA_LOCATIONS",
    "EGRESS_MODES",
    "GPU_TYPES",
    "OPERATING_SYSTEMS",
    "PROVIDERS",
    "REGIONS",
    "SLUGS",
    "STANDARD_SIZES",
    "AccountLimit",
    "AccountlessTrial",
    "ActivityAction",
    "ActivityEvent",
    "ActivityEventFailed",
    "ActivityEventSucceeded",
    "ActivityList",
    "ActivityOutcome",
    "ActivitySummary",
    "ActivitySummaryDay",
    "ActivitySummaryProvider",
    "ActivitySummaryProvidersItem",
    "ActivitySummaryProvidersItemDaysItem",
    "Agent",
    "AgentList",
    "AgentLogs",
    "AgentNativeSetup",
    "AgentPreset",
    "AgentPresetList",
    "AgentRouting",
    "AgentRoutingDict",
    "AgentSessionRequest",
    "AgentSessionRequestDict",
    "AgentSetup",
    "AgentSetupChoice",
    "AgentSetupRequest",
    "AgentSetupRequestDict",
    "AgentSetupRequestOptionsDict",
    "AgentSetupStep",
    "AgentSetupStepKind",
    "AgentSshRequest",
    "AgentSshRequestDict",
    "AgentStage",
    "AgentStatus",
    "AgentWebApp",
    "AgentWebLink",
    "AgentWebPreview",
    "AgentWebSignInRequest",
    "AgentWebSignInRequestDict",
    "AgentWebSignInRequestOptionsDict",
    "AlertSettings",
    "AmbassadorClaimRequest",
    "AmbassadorClaimRequestDict",
    "AmbassadorClaimRequestOptionsDict",
    "AmbassadorGrant",
    "AmbassadorProgram",
    "AmbassadorProgram_1",
    "AmbassadorProofType",
    "AmbassadorState",
    "AmbassadorStatus",
    "AmbassadorWaitlist",
    "AnonymousLeaderboardEntry",
    "ApiError",
    "ArchitecturePick",
    "AttachTicket",
    "AutoTopUp",
    "AutoTopUpChange",
    "AutoTopUpLimit",
    "AutoTopUpLimitAmount",
    "AutoTopUpLimitAmountDict",
    "AutoTopUpLimitCount",
    "AutoTopUpLimitCountDict",
    "AutoTopUpLimitDict",
    "AutoTopUpRequest",
    "AutoTopUpRequestDict",
    "AutoTopUpRequestOptionsDict",
    "AwsRoleGrant",
    "AzureRoleGrant",
    "Badge",
    "Balance",
    "BenchmarkHistory",
    "BenchmarkHistoryDay",
    "BenchmarkHistoryResult",
    "BenchmarkHistoryRun",
    "BenchmarkResult",
    "Billing",
    "BillingPlanChoicesItem",
    "BillingPortalSession",
    "BodyTooLargeError",
    "BodyTooLargeErrorProblem",
    "BoxCpu",
    "BoxDisk",
    "BoxGpu",
    "BoxMemory",
    "BoxMonitor",
    "BoxNetwork",
    "BoxProcess",
    "BoxSnapshot",
    "BoxSnapshotList",
    "BrandImage",
    "CapyKey",
    "CatalogArchitectures",
    "CatalogBenchmarkTerms",
    "CatalogBrandTerms",
    "CatalogFlag",
    "CatalogGpus",
    "CatalogGpusValueItem",
    "CatalogLimit",
    "CatalogList",
    "CatalogOperatingSystems",
    "CatalogText",
    "CiAccount",
    "CiAccountList",
    "CiInstallation",
    "CiInstallationList",
    "CiJob",
    "CiJobCompleted",
    "CiJobConclusion",
    "CiJobInProgress",
    "CiJobList",
    "CiJobQueued",
    "CiLane",
    "CiProvider",
    "CiProviderList",
    "CiRunnerFailure",
    "ClaimAccountlessRequest",
    "ClaimAccountlessRequestDict",
    "ClaimedOrganization",
    "CommandId",
    "ConcurrencyLimitReachedError",
    "ConcurrencyLimitReachedErrorProblem",
    "ConflictError",
    "ConflictErrorProblem",
    "ConnectGitlabProjectRequest",
    "ConnectGitlabProjectRequestDict",
    "CreateAgentRequest",
    "CreateAgentRequestDict",
    "CreateAgentRequestOptionsDict",
    "CreateAttempt",
    "CreateAttemptFailure",
    "CreateFailureReason",
    "CreateKeyRequest",
    "CreateKeyRequestDict",
    "CreateKeyRequestOptionsDict",
    "CreateOAuthAppRequest",
    "CreateOAuthAppRequestDict",
    "CreateSandboxHeaders",
    "CreateSandboxRequest",
    "CreateSandboxRequestDict",
    "CreateTemplateRequest",
    "CreateTemplateRequestDict",
    "CreateUsageShareRequest",
    "CreateUsageShareRequestDict",
    "CreatedKey",
    "CreatedWebhook",
    "CredentialChoice",
    "CredentialChoices",
    "CredentialChoicesRequest",
    "CredentialChoicesRequestDict",
    "CredentialField",
    "CredentialFields",
    "CredentialFieldsDict",
    "CredentialRejectedError",
    "CredentialRejectedErrorProblem",
    "CreditCheckout",
    "CreditPurchaseRequest",
    "CreditPurchaseRequestDict",
    "CreditTerms",
    "DataLocation",
    "DetachedExec",
    "DetachedExecRequest",
    "DetachedExecRequestDict",
    "DetachedExecRequestOptionsDict",
    "DeviceSignIn",
    "DeviceSignInPick",
    "DeviceSignInPickDict",
    "DeviceSignInPoll",
    "DeviceSignInPollDict",
    "DeviceSignInPool",
    "DeviceSignInState",
    "DeviceSignInStateChoose",
    "DeviceSignInStateLinked",
    "DeviceSignInStatePending",
    "DiskPriceKind",
    "EgressMode",
    "EgressPolicy",
    "EgressPolicyAllowAll",
    "EgressPolicyAllowAllDict",
    "EgressPolicyAllowlist",
    "EgressPolicyAllowlistDict",
    "EgressPolicyDenyAll",
    "EgressPolicyDenyAllDict",
    "EgressPolicyDict",
    "Energy",
    "EnergyComparisonsItem",
    "Estimate",
    "EstimateList",
    "EstimatePayer",
    "EstimateRequest",
    "EstimateRequestDict",
    "ExecEvent",
    "ExecEventEncoded",
    "ExecEventError",
    "ExecEventExit",
    "ExecEventStderr",
    "ExecEventStdout",
    "ExecRequest",
    "ExecRequestDict",
    "ExecRequestOptionsDict",
    "ExecResult",
    "ExecSandboxRequest",
    "ExecSandboxRequestDict",
    "ExecSandboxRequestOptionsDict",
    "ExtendSandboxRequest",
    "ExtendSandboxRequestDict",
    "FeedStatus",
    "FileDetails",
    "FileEntry",
    "FileEntryType",
    "FileList",
    "FileTarget",
    "ForbiddenError",
    "ForbiddenErrorProblem",
    "FullLeaderboard",
    "FullLeaderboardSandboxCounts",
    "GithubInstallation",
    "GithubInstallationList",
    "GitlabProject",
    "GitlabProjectList",
    "GoogleRoleGrant",
    "Gpu",
    "GpuDict",
    "GpuType",
    "HackathonBoard",
    "HackathonBoardEntry",
    "Health",
    "HealthChecks",
    "HostedAgentBox",
    "HostedAgentCheckout",
    "HostedAgentCheckoutRequest",
    "HostedAgentCheckoutRequestDict",
    "HostedAgentCheckoutRequestOptionsDict",
    "HostedAgentInterval",
    "HostedAgentPrices",
    "HostedAgentSlots",
    "HostedSlotAvailableError",
    "HostedSlotAvailableErrorProblem",
    "Hostname",
    "HostnameDraw",
    "HostnameRequest",
    "HostnameRequestDict",
    "IncidentImpact",
    "InsufficientCreditError",
    "InsufficientCreditErrorProblem",
    "InvalidRequestError",
    "InvalidRequestErrorProblem",
    "KeptAliveSandbox",
    "Key",
    "KeyApi",
    "KeyApiSpend",
    "KeyList",
    "KeyManagement",
    "KeyManagementSpend",
    "KeyPerson",
    "KeyPersonSpend",
    "Leaderboard",
    "LeaderboardEntry",
    "LiveCheckOutcome",
    "LiveCheckResult",
    "LiveSandboxStatus",
    "LiveSandboxes",
    "LiveUsage",
    "MonthlyCost",
    "MonthlyCostList",
    "MonthlyCostListByUse",
    "NoBenchmarkReason",
    "NoHostedAgentSlotError",
    "NoHostedAgentSlotErrorProblem",
    "NoProviderAvailableError",
    "NoProviderAvailableErrorProblem",
    "NotFoundError",
    "NotFoundErrorProblem",
    "OAuthApp",
    "OAuthAppList",
    "Offer",
    "OpenSourceClaim",
    "OpenSourceClaimRequest",
    "OpenSourceClaimRequestDict",
    "OpenSourceGrant",
    "OpenSourceRepository",
    "OpenSourceRepositoryList",
    "OperatingSystem",
    "OperatingSystemPick",
    "OperatingSystemPick_1",
    "PaidPlan",
    "PipelineRun",
    "PipelineRunList",
    "PipelineRunParallelItem",
    "PipelineRunSummary",
    "Plan",
    "PlanBiller",
    "PlanSource",
    "PortPreview",
    "PricedRegion",
    "PricedSlug",
    "Pricing",
    "ProInterval",
    "ProPrice",
    "ProblemReportReceipt",
    "ProblemReportRequest",
    "ProblemReportRequestDict",
    "ProblemReportRequestOptionsDict",
    "Process",
    "ProcessRequest",
    "ProcessRequestDict",
    "ProcessRequestOptionsDict",
    "ProcessStatus",
    "ProcessTerminal",
    "ProcessTerminalDict",
    "ProviderBenchmarkHistory",
    "ProviderBenchmarkRun",
    "ProviderBenchmarkRun_1",
    "ProviderBoard",
    "ProviderBoardEntry",
    "ProviderBoardEntryCreateLatencyMs",
    "ProviderBoardEntryGpuPricesItem",
    "ProviderBoardEntryPricesItem",
    "ProviderBoardEntryUptime",
    "ProviderCatalog",
    "ProviderCatalogEntry",
    "ProviderCatalogEntryBrand",
    "ProviderCatalogEntryCapabilities",
    "ProviderCatalogEntryCapabilities_1",
    "ProviderCatalogEntryCreateLatencyMs",
    "ProviderCatalogEntryDiskPrice",
    "ProviderCatalogEntryLimits",
    "ProviderCatalogEntryLimits_1",
    "ProviderCatalogEntryLinks",
    "ProviderCatalogEntryMeasured",
    "ProviderCatalogEntryNotMeasured",
    "ProviderCatalogEntryOperatingSystems",
    "ProviderCatalogEntryOperatingSystems_1",
    "ProviderCatalogEntryPolicy",
    "ProviderCatalogEntryPolicy_1",
    "ProviderCatalogEntryPricesItem",
    "ProviderCatalogEntryRates",
    "ProviderCatalogEntryUptime",
    "ProviderCatalogEntry_1",
    "ProviderCatalogEntry_1Measured",
    "ProviderCatalogEntry_1NotMeasured",
    "ProviderCatalogEntry_1NotMeasuredCreateLatencyMs",
    "ProviderCredential",
    "ProviderCredentialList",
    "ProviderError",
    "ProviderErrorProblem",
    "ProviderFeatures",
    "ProviderPreferences",
    "ProviderPreferencesDict",
    "ProviderSecurity",
    "ProviderSort",
    "ProviderStatus",
    "ProviderUptimeDay",
    "ProviderUptimeHistory",
    "ProviderUptimeWindow",
    "Provider_1",
    "Provider_2",
    "ProvisionAccountlessRequest",
    "ProvisionAccountlessRequestDict",
    "RateCardBasis",
    "RateLimitedError",
    "RateLimitedErrorProblem",
    "RedirectSignIn",
    "RedirectSignInAnswer",
    "RedirectSignInAnswerDict",
    "Region",
    "RegionalProOffer",
    "RelayAck",
    "RelayExit",
    "RelayMessage",
    "RelayPresence",
    "ReverificationRequiredError",
    "ReverificationRequiredErrorProblem",
    "RoleGrantUnconfiguredError",
    "RoleGrantUnconfiguredErrorProblem",
    "RouteLane",
    "RoutePreview",
    "RoutePreviewProof",
    "RoutePreviewProofCheapest",
    "RoutePreviewRequest",
    "RoutePreviewRequestProvider",
    "RoutePreviewStreamItem",
    "RoutePreviewStreamItemSortsItem",
    "RoutePreviewTerms",
    "RouteRefusal",
    "RouteSort",
    "Sandbox",
    "SandboxCost",
    "SandboxCreating",
    "SandboxDestroyed",
    "SandboxDestroying",
    "SandboxEgress",
    "SandboxFailed",
    "SandboxList",
    "SandboxPaused",
    "SandboxPayer",
    "SandboxReuse",
    "SandboxRunning",
    "SandboxSshRequest",
    "SandboxSshRequestDict",
    "SandboxStatus",
    "SecurityDataLocation",
    "SecurityList",
    "SecurityText",
    "SetAlertSettingsRequest",
    "SetAlertSettingsRequestDict",
    "SetStatsVisibilityRequest",
    "SetStatsVisibilityRequestDict",
    "SharedStats",
    "SharedStatsLargestSandbox",
    "SharedStatsLongestRun",
    "SharedStatsOrganization",
    "SharedStatsStreak",
    "SharedStatsUnitKind",
    "SharedStatsUnits",
    "SharedUsage",
    "SharedUsageFigure",
    "ShortLivedProvidersError",
    "ShortLivedProvidersErrorProblem",
    "Slug",
    "Snapshot",
    "SnapshotList",
    "SnapshotSandboxRequest",
    "SnapshotStatus",
    "SortOrder",
    "SpendLimit",
    "SpendLimitDict",
    "SpendLimitPeriod",
    "SpendLimitReachedError",
    "SpendLimitReachedErrorProblem",
    "SponsoredCodeRedemption",
    "SponsoredCodeRedemptionDict",
    "SponsoredGrant",
    "SponsoredGrantList",
    "SponsoredHoursGrant",
    "SponsorshipApplicationRequest",
    "SponsorshipApplicationRequestDict",
    "StandardSize",
    "StartupApplication",
    "StartupApplicationRequest",
    "StartupApplicationRequestDict",
    "StartupApplicationRequestOptionsDict",
    "StartupGrant",
    "Stats",
    "StatsDay",
    "StatsLargestSandbox",
    "StatsLongestRun",
    "StatsShare",
    "StatsStreak",
    "StatsUnit",
    "StatsUnitKind",
    "StatsUnits",
    "StatsVisibility",
    "StatsVisibilityLevel",
    "StopCommandRequest",
    "StoppedCommand",
    "StudentGrant",
    "SubscriptionCheckout",
    "SubscriptionCheckoutRequest",
    "SubscriptionCheckoutRequestDict",
    "SubscriptionCheckoutRequestOptionsDict",
    "SubscriptionPlan",
    "Template",
    "TemplateBuild",
    "TemplateBuildStatus",
    "TemplateDockerfileSource",
    "TemplateDockerfileSourceDict",
    "TemplateImageSource",
    "TemplateImageSourceDict",
    "TemplateList",
    "ThemeBrandImage",
    "UnauthorizedError",
    "UnauthorizedErrorProblem",
    "UnavailableError",
    "UnavailableErrorProblem",
    "UnhealthyError",
    "UnhealthyErrorProblem",
    "UnlistedProvider",
    "UnsupportedError",
    "UnsupportedErrorProblem",
    "UpdateKeyRequest",
    "UpdateKeyRequestDict",
    "UpdateOAuthAppRequest",
    "UpdateOAuthAppRequestDict",
    "UploadFinishRequest",
    "UploadFinishRequestDict",
    "UploadStart",
    "UploadStartPartsItem",
    "UploadStartRequest",
    "UploadStartRequestDict",
    "UsableKey",
    "UsableKeyList",
    "Usage",
    "UsageDay",
    "UsageHistory",
    "UsageHour",
    "UsagePeriod",
    "UsageShare",
    "UsageShareFigure",
    "UsageShareList",
    "UsageTotal",
    "UsageTotals",
    "VendorIncident",
    "VendorIncidentRead",
    "Webhook",
    "WebhookEvent",
    "WebhookFailure",
    "WebhookRequest",
    "WebhookRequestDict",
    "WebhookRequestOptionsDict",
]
