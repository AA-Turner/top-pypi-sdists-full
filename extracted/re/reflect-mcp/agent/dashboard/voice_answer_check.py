# @scry.entry
# id: code.voice-answer-check~fc36efc5
# kind: code
# status: active
# weight: 0.7
# tags: ["topic:voice", "voice", "topic:voice-tools", "voice-tools",
#        "topic:question-registry", "question-registry",
#        "scope:dashboard", "dashboard", "overseer",
#        "check_already_answered", "already-answered"]
# summary: >
#   The Overseer's check_already_answered tool (unit U1 of
#   design.check-already-answered~e96be37c): when the originator says
#   something was already answered, decided, said or done, this reads the
#   question registry itself. A recorded answer returns at once (letters,
#   time, delivery state) and starts no ask. Otherwise code starts one
#   reflect ask through the same create_job path ask_reflect uses, whose
#   text holds the fixed instruction verbatim, the question block with
#   options, the originator's spoken lines (from the posing ask's start
#   when the registry holds its id, else the current call) and the claim.
#   No path records an answer. Every call leaves one row in
#   answer-check-log.jsonl (voice_answer_check_log). Claim-side resolution follows the
#   architect ruling of 2026-12-28: numbers resolve only in reference
#   shape (question N), ordinary English words and single NATO words
#   never resolve even when they match a held or last-held letter, NATO
#   runs and typed non-word tokens resolve, and the explicit question
#   argument is unchanged; a claim that names no question starts the
#   checking ask with no question block. Also: check_already_answered,
#   already answered, I think we already answered that, implied answer,
#   recorded checking, FIXED_INSTRUCTION, spoken lines, voice-turns,
#   claim, question resolution by number letters NATO, ordinary word
#   never resolves, incidental number, stoplist, false positive wrong
#   recorded answer, claim-side resolution ruling, exhaustive
#   stoplist sweep over the used key pool and the next triple
#   pool (word list + interjections/letter-names/notes/Greek/
#   abbreviations), typed non-word keys still resolve, U1.
#   A number is looked up as a question and as an action item and the
#   answer says which it matched; "item 250" means the item.
# rationale: >
#   The Overseer agreed from memory or read show_question's "open" as
#   proof the originator never answered; 39 such claims in eleven days of
#   voice logs, 20 answered with no tool call. Code, not the model, must
#   read the registry and write what the checking fork is told.
# applies: >
#   changing check_already_answered or its ask text, debugging a wrong
#   already-answered reply, changing how spoken lines are gathered for a
#   check, changing the check log, changing claim-side question
#   resolution or its stoplist
# seeded_questions:
#   - "What does check_already_answered do when an answer is recorded?"
#   - "What text does the already-answered check ask carry?"
#   - "check_already_answered implementation"
#   - "already answered check spoken lines cutoff"
#   - "Why does an ordinary word in a claim not resolve to a question?"
#   - "claim-side resolution stoplist incidental number"
#   - "Why does the stoplist cover the whole key pool and the next triple pool?"
#   - "stoplist exhaustive sweep word list em ma sh ta om"
# depends_on:
#   - "design.check-already-answered~e96be37c"
# @scry.entry.end
"""The already-answered check: read the registry, else start one ask.

``check`` is the whole tool. Both routes call it: the webhook route
(voice_server_tools) and the page route (voice_page), so ElevenLabs and
Gemini Live calls get the same behavior. Nothing here calls the
registry's answer surface.
"""
from __future__ import annotations

import re
import time
from pathlib import Path
from typing import Any, Callable, Optional

from agent.dashboard import voice_answer_check_log as answer_log
from agent.dashboard import voice_item_ref
from agent.dashboard import voice_nato
from agent.lib import questions as Q

# The fixed instruction code puts at the top of the ask, verbatim
# (design.check-already-answered~e96be37c, U1).
FIXED_INSTRUCTION = (
    "The originator believes this was already answered or decided. Check "
    "it and change nothing. Do not run `reflect question answer`. Look, "
    "in order: (1) the registry record of the question and of the other "
    "questions posed by the same ask; (2) the originator's spoken lines "
    "from the ask that posed the question until now; (3) the ask ledger, "
    "with `reflect ask search`, for the number and for words of the "
    "question, on all dates; (4) his messages to the posing track, only "
    "if a track posed it or he names another channel. Start your reply "
    'with one of "Recorded:", "Said, not recorded:" or "Not found:". For '
    '"Said, not recorded:" quote his words with their time, name the '
    "option they point to and what they leave open, and give the letters "
    'to say. For "Not found:" say what you searched and pose the question '
    "again whole."
)

LINES_CHARS = 12000     # the newest spoken lines up to this many characters
_CLAIM_NUMBER = re.compile(r"question\s+(?:number\s+)?(\d+)", re.I)
_WORD = re.compile(r"[A-Za-z]+")
# Ordinary words never resolve from the claim, even when one matches a
# held or last-held letter (architect ruling + post-land residual check
# 2026-12-28; lesson.stoplist-must-cover-whole-key-pool~10b1957e). The
# list is an exhaustive sweep, not a sample: every word of length <= 3
# over the registry's key alphabet (a-z minus n, y) from a public word
# list, plus interjections, letter-names, solfege, Greek letters and
# common abbreviations, plus the singles a i o u r. It covers the whole
# exhausted pair pool and the triple pool the allocator hands out next.
# Safe direction is to not resolve: a false negative costs only the
# checking ask; a wrong resolve reads a confident wrong answer aloud.
# Typed non-word keys (qf, xk, zb, ...) are absent and still resolve.
_STOP = set("""
a aa aaa aah aal aam aas ab aba abb abc abd abe abl abo abp abr abs
abt abu abv ac acc ace ach ack act ad ada adc add ade adj adm ado adp
ads adv adz ae aeq aer aes aet af afb afd aff aft ag aga age ago agr
agt ah aha ahi aho ahs aht ahu ai aid aik ail aim air ais ait aix aj
ak aka ake ako aku al ala alb alc ald ale alf alg alk all alo alp als
alt alw am ama amb ame ami amp amt amu an and any ao aob aor ap apa
ape aph apl app apr apt apx aq ar ara arb arc are arf arg ark arm aro
arr ars art aru arx as asa asb ase asg ash ask asp ass ast at ata ate
ati atm att au aud auf aug auh auk aul aum aus aux av ava ave avg avo
aw awa awd awe awk awl awm ax axe az azo ba baa bab bac bad bae bag
bah bai bal bam bap bar bas bat baw bb bbl bbs bc bcd bcf bch bd bde
bdl bds be bea bec bed bee bef beg bel ber bes bet bf bg bhd bhp bi
bib bid big bim bio bis bit biz bk bkg bks bkt bl bld blk blo bls bm
bo boa bob boc bod boe bog boh bol bom boo bop bor bos bot bow box bp
bpi bps bpt br bra brl bro brr bs bsf bsh bt btl btu bu bub bud bug
bul bum bur bus but buz bv bvt bx bxs by bz ca cab cad caf cag cai cal
cam can cap car cat cav caw cb cc ccm ccw cd cdf cdg cdr ce cee cep cf
cfd cfh cfi cfm cfs cg cgm cgs ch cha che chg chi chm cho chs ci cia
cid cie cif cig cir cis cit civ ck ckw cl cli clk clo clr cm cmd cml
co cob cod coe cog col com coo cop cor cos cot cow cox coz cp cpd cpi
cpl cpm cpo cps cpt cpu cq cr crc cre crl cro crs cru cs csc csi csk
csp cst csw ct cte ctf ctg cto ctr cts cu cub cud cue cuj cul cum cup
cur cut cv cwm cwo cwt da dab dad dae dag dah dak dal dam dao dap dar
das dat dau daw db dbl dc dca dcb dd ddt de dea deb dec dee def deg
dei del dem dep der des det dev dew dex dft dg dha dhu di dia dib did
die dif dig dil dim dip dir dis dit div dix dj dk dkg dkl dkm dks dl
dlr dm do doa dob doc dod doe does dog doh dol dom don doo dop dor dos
dot dow doz dp dpt dr ds dsp dsr dt dtd du dub duc dud due dug dui dum
duo dup dur dux dv dwt dx dz dzo ea ead eam ear eat eau ebb ec ecb eco
ecu ed edh edo edp eds ee eel eer ef eff efl efs eft eg egg ego eh eir
eke el ela elb eld elf eli elk ell elm els elt em eme emf emm emp ems
emu eo eof eom eos ep epa epi eq er era erd ere erf erg erk err ers es
esc esd ese esp esq ess est esu et eta etc eth eu ev eva eve evg ew
ewe ex exp exr ext ez fa fab fac fad fae fag fam faq far fas fat fax
fb fbi fc fcp fcs fe fec fed fee feh fei fem fer fet feu few fez ff
ffa fg fi fib fid fie fig fil fip fir fit fix fiz fl flb fld fll flo
flu fm fmt fo fob fod foe fog foh fol foo fop for fot fou fow fox fp
fpm fps fr fra fro frs frt fs ft fth fu fub fud fug fum fur fut fv fw
fwd fx fz ga gab gad gae gag gaj gal gam gap gar gas gat gau gaw gaz
gb gc gcd gd gds ge geb ged gee gel gem geo ger ges get gez gf ggr ghi
gi gib gid gie gif gig gil gim gio gip gis git gl glb gld glt gm go
goa gob god gog goi gol goo gor gos got gou gov gox gp gpd gph gpm gps
gr gra gre grf gro grr grs grx gs gt gtc gtd gte gtt gu gud gue gul
gum gup gur gus gut guv guz gv ha hab had hae haf hag hah haj hak hal
ham hao hap has hat hau hav have haw hb hcb hcf hcl hd he hed hee heh
hei hel hem heo hep her hes het hew hex hey hf hg hgt hhd hi hia hic
hid hie him hip hir his hit hk hl hld hm hmm ho hob hoc hod hoe hog
hoi hol hom hoo hop hor hot how hox hp hq hr hrs hs hsi ht hts hu hub
hud hue hug huh hui huk hum hup hut hv hw hwa hwt hz i ia iao ib iba
ibm ibo ic ice ich id ida ide ido ids ie if ife iff ifs ig ihi ihp ihs
ii iii ijo ik ike il ila ile ilk ill im ima imi imp imu in io iof ios
iou ip iph ipl ipm ipr ips iq iqs ir ira ire irk irs is ise ish isl
ism iso ist isz it ita itd ito its iud iv iva ive iw iwa ix ja jab jad
jag jah jai jak jam jap jar jat jaw jcl jct jd jed jee jef jeg jem jer
jet jeu jew jg ji jib jig jim jk jms jo job joe jog jos jot jow jr js
jt ju jud jug jur jus just jut juv jv ka kab kae kaf kai kaj kal kam
kas kat kaw kb kc kea keb ked kee kef keg kep ker ket kex kg kgf kgr
kha khi khu ki kid kie kif kil kim kip kit kl km ko koa kob koi kol
kop kor kos kou kpc kph kr kra krs kru ks ksi kt kua kue kui kv kw la
lab lac lad lag lah lai lak lam lao lap lar las lat lav law lax laz lb
lbf lbs lbw lc lca lcd lcm ld ldg le lea led lee leg lei lek leo lep
ler les let leu lev lew lex lf lg lh lhb lhd li lib lid lie lif lig
lim lip liq lir lis lit liv liz ll llb lm lo loa lob loc lod loe lof
log loo lop loq lor lot lou low lox lp lpm lr ls lsc lst lt ltr lu lub
luc lud lue lug lui lum luo lur lut lux lv lwl lwm lwo lwp lx lxx ma
mab mac mad mae mag mah mal mam mao map mar mas mat mau maw max may mb
mbd mc mcf mcg md me mea med mee meg mel mem meo meq mer mes met meu
mev mew mf mfd mfg mfr mg mgd mgr mgt mh mhg mho mhz mi mia mib mid
mig mil mim mir mis mit mix mk mks mkt ml mlx mm mmf mmm mo moa mob
moc mod moe mog moi mol mom moo mop mor mos mot mou mow mp mpb mpg mph
mr mrs mru ms msg msl mss mt mtd mtg mts mtx mu mud mug mum mus mut
mux mv mw mwa mx mxd my new no nor not now o oad oaf oak oam oar oat
ob oba obb obe obi obj obl obs obv oc oca och ock oct od oda odd ode
ods odz oe oer oes of off ofo oft og oh ohm oho ohs ohv oi oie oii oik
oil oj ok oka okay oke oki ol ola old ole olm olp om oms on one oof
ooh oos oot op opa ope opp ops opt or ora orb orc ord ore orf org orl
ors ort os osc ose osi ot otc oto oud ouf oui our out ova ow owd owe
owk owl owt ox oz ozs pa pac pad pah pal pam pap par pas pat pau pav
paw pax pb pbx pc pcf pci pcm pct pd pdl pdq pe pea ped pee peg peh
pep per pes pet pew pf pfc pfd pfg pfx pg ph phi pho phr pht phu pi
pia pic pie pig pik pil pim pip pir pis pit piu pix pk pkg pks pkt pl
plf pli plu pm pmk pmt po poa pob pod poe poh poi pol pom pop por pos
pot pow pox poz pp ppa ppb ppd pph ppi ppl ppm ppr pps ppt pq pr pre
prf pro prp prs ps psf psi pst psw pt pta pte ptg ptp pts ptt pu pua
pub pud pug pul pup pur pus put pvt pwr pwt px qa qaf qat qe qed qh qi
qid ql qm qp qqv qr qrs qs qt qtd qto qtr qts qu qua que qui quo qv r
ra rab rad rag rah raj ram rap ras rat raw rax rc rcd rct rd re rea
reb rec red ree ref reg reh rei rel rem rep req res ret rev rew rex rf
rfb rfs rfz rg rh rha rhb rhd rhe rho ri ria rib ric rid rie rig rik
rim rio rip rit riv rix rld rle rm rms ro rob roc rod roe rog roi rok
rom roo ros rot row rox rpm rps rpt rs rt rte rti rtw rua rub rud rue
rug rum rus rut rux rv rwd rx sa saa sab sac sad sae sag sah sai said
saj sak sal sam sao sap sar sat sau sav saw sax say sb sc scf sch sci
scr sct sd sds se sea sec sed see seg sei sel sem sep seq ser set sew
sex sf sfm sfz sg sgd sh sha she shh shi sho shp shr sht shu si sia
sib sic sid sie sig sil sim sip sir sis sit six sk ski sl sla sld slt
sm sma sml so sob soc sod soe sog soh sok sol sop sos sot sou sov sow
sox sp spa spl spp sps spt sq sqd sqq sr sri ss ssi ssp ssu st sta std
stg stk stm str stu su sub sud sue suf sui suk sum sup suq sur sus suu
suz sv svc sw swa ta taa tab tad tae tag tai taj tal tam tao tap tar
tas tat tau tav taw tax tb tbs tc tch tck td tdr te tea tec ted tee
tef teg tel tem ten ter tew tex tez tfr tg tgt th tha that the this
tho ti tib tic tid tie tig til tim tip tis tit tiu tji tk tkt tlo tlr
tm tmh to toa tob tod toe tog toi tol tom too top tor tos tot tou tov
tow tox tp tpd tph tpi tpk tpm tps tr tra trf tri trp trs trt ts tsi
tsk tsp tss tst tu tua tub tue tug tui tum tup tur tut tux tv twa twi
two twp tx txt u ubc ubi uc uca ud udi udo uds ufo ufs ug ugh ugt uh
uhs ui uit uji uk uke ula ule ull ult ulu um ume umm ump umu up upo
ups ur ura urb urd ure urf uri uro urs uru us usa use ush ust usu usw
ut uta ute uti uts utu uv uva ux va vac vag vai val var vas vat vau
vav vaw vax vb vc vd ve vee veg vei vel ver vet vex vg vi via vic vie
vii vil vim vip vis viz vl vm vo voc vod voe vog vol vow vox vp vr vs
vss vt vu vug vum vv wa wab wac wad wae waf wag wah wap war was wat
waw wax wb wc wd we wea web wed wee wef wei wem wer wes wet wf wg wh
wha what when whf who whr whs why wi wid wig will wim wir wis wit with
wiz wjc wk wl wm wmk wo woa wob wod woe wog wok won woo wop wos wot
wow wpm wr wro ws wt wu wud wup wur wus wut wv xat xc xcl xd xed xi
xii xis xiv xix xr xs xu xvi xw xx xxi xxv xxx yes yet you za zac zad
zag zak zap zar zat zax zea zed zee zek zel zep zer zho zig zip zit zo
zoa zod zoo zs
""".split())


def _view_by_ref(root: Optional[Path], raw: str) -> Optional[dict]:
    """One question view by number or letters, NATO words included."""
    parsed = Q.parse_ref(voice_nato.nato_to_letter(raw)
                         if voice_nato.is_spoken(raw) else raw)
    if parsed is None:
        return None
    kind, val = parsed
    if kind == "n":
        out = Q.show(n=val, root=root)
        return out.get("question") if out.get("found") else None
    out = Q.show(key=val, root=root)
    return out.get("open") or out.get("last_holder")


def resolve(root: Optional[Path], question: Any, claim: str) -> Optional[dict]:
    """The question the claim is about: by the argument, by a number in
    the claim, or by letters (typed or NATO) in the claim. None when the
    claim names none or names more than one."""
    raw = str(question if question is not None else "").strip()
    if raw:
        return _view_by_ref(root, raw)
    m = _CLAIM_NUMBER.search(claim)
    if m:
        out = Q.show(n=int(m.group(1)), root=root)
        if out.get("found"):
            return out["question"]
    # Letters: each bare 1-3 letter token, and each run of NATO words.
    words = _WORD.findall(claim)
    found: dict[int, dict] = {}
    for i, w in enumerate(words):
        low = w.lower()
        # A typed token resolves only when it is not an ordinary word
        # and not a single NATO word (echo, delta, India, Oscar...).
        cands = ([low] if 1 <= len(low) <= 3 and low not in _STOP
                 and not voice_nato.is_spoken(w) else [])
        for length in (2, 3):
            run = " ".join(words[i:i + length])
            if len(words[i:i + length]) == length and voice_nato.is_spoken(run):
                cands.append(voice_nato.nato_to_letter(run))
        for key in cands:
            out = Q.show(key=key.lower(), root=root)
            v = out.get("open") or out.get("last_holder")
            if v is not None:
                found[v["n"]] = v
    if len(found) == 1:
        return next(iter(found.values()))
    return None


# "item 250", "action item:250": the number names an action item.
_ITEM_ARG = re.compile(r"^(?:action\s*)?item\s*[:#]?\s*(\d+)$", re.I)
_CLAIM_ITEM = re.compile(r"\bitem\s*(?:number\s+|[:#]\s*)?(\d+)", re.I)


def _numbers_named(question: Any, claim: str) -> tuple[Optional[int], bool]:
    """(number, item only). A bare number may be a question or an action
    item, so both are looked up. "item N" means the item."""
    raw = str(question if question is not None else "").strip()
    if raw:
        m = _ITEM_ARG.match(raw)
        if m:
            return int(m.group(1)), True
        return (int(raw), False) if raw.isdigit() else (None, False)
    m = _CLAIM_ITEM.search(claim)
    if m:
        return int(m.group(1)), True
    m = _CLAIM_NUMBER.search(claim)
    return (int(m.group(1)), False) if m else (None, False)


def _question(root: Optional[Path], n: Optional[int]) -> Optional[dict]:
    if n is None:
        return None
    out = Q.show(n=n, root=root)
    return out.get("question") if out.get("found") else None


def _is_answered(view: Optional[dict]) -> bool:
    return bool(view is not None and view.get("state") == "answered"
                and view.get("answers"))


def _item_say(info: dict, view: Optional[dict]) -> str:
    """One or two sentences on an action item, its question included."""
    n = info["item"]
    if not info["closed"]:
        return f"Action item {n} is still open: {info['need']}."
    say = f"Action item {n} is completed: {info['need']}."
    if _is_answered(view):
        return (say + " " + Q.render_spoken(view).strip() + " "
                + _delivery_say(view.get("delivery") or {}))
    return say + (f" Outcome: {info['outcome']}." if info["outcome"] else "")


def _recorded(say: str, view: Optional[dict], matched: str,
              item: Optional[int], outcome: str = "") -> dict:
    ans = view["answers"][-1] if _is_answered(view) else {}
    return {"state": "recorded", "say": say, "ask_id": None,
            "matched": matched,
            "answer": {"n": view["n"] if view is not None else None,
                       "item": item, "keys": ans.get("keys") or [],
                       "text": ans.get("text") or (outcome or None),
                       "ts": ans.get("ts"),
                       "delivery": (view or {}).get("delivery") or {}}}


def _delivery_say(delivery: dict) -> str:
    """One sentence: whether the answer reached the work it decides."""
    if not isinstance(delivery, dict) or delivery.get("state") == "none":
        return "No delivery is on record."
    if delivery.get("state") == "delivered":
        return "It was delivered."
    reached = delivery.get("reached") or []
    owed = delivery.get("owed") or []
    if reached and not owed:
        return "It reached " + ", ".join(reached) + "."
    if owed:
        return ("It has not reached " + ", ".join(owed) + " yet."
                if not reached else
                "It reached " + ", ".join(reached) + "; "
                + ", ".join(owed) + " is still owed.")
    if delivery.get("noticed"):
        return "The posing track was told."
    return "No delivery is on record."


def _epoch(iso: str) -> Optional[float]:
    from agent.dashboard import running_context as rc  # noqa: PLC0415
    return rc._epoch(str(iso or ""))


def _fmt_lines(lines: list[dict]) -> str:
    out, total = [], 0
    for line in reversed(lines):          # keep the newest within the cap
        at = time.strftime("%H:%M:%SZ", time.gmtime(line["ms"] / 1000.0))
        row = f"[{at}] {line['text']}"
        if total + len(row) > LINES_CHARS:
            break
        out.append(row)
        total += len(row)
    return "\n".join(reversed(out))


def _originator_since(cutoff_ms: int, now_ms: int) -> list[dict]:
    """The originator's spoken lines from cutoff to now, across days.
    Reads the turn log through call_summary's parser (corrections
    applied); the current call alone is call_summary.call_lines."""
    from agent.dashboard import call_summary as cs  # noqa: PLC0415
    d = cs._log_dir()
    day = time.strftime("%Y-%m-%d", time.gmtime(cutoff_ms / 1000.0))
    files = [p for p in reversed(cs._dated_files(d))
             if cs._DATED.match(p.name).group(1) >= day]
    files.append(d / cs.LOG_NAME)
    events = []
    for path in files:
        try:
            raw = path.read_bytes()
        except OSError:
            continue
        for row in raw.split(b"\n"):
            e = cs._event(row)
            if e is not None and cutoff_ms <= (e["ms"] or 0) <= now_ms:
                events.append(e)
    events.sort(key=lambda e: e["ms"] or 0)
    return [l for l in cs._lines(events) if l["who"] == "originator"]


def _spoken_lines(root: Optional[Path], view: Optional[dict],
                  jobs: list[dict], now: float) -> tuple[str, str]:
    """(source description, formatted originator lines)."""
    from agent.dashboard import call_summary as cs  # noqa: PLC0415
    now_ms = int(now * 1000)
    ask_id = str(((view or {}).get("by") or {}).get("ask_id") or "")
    if ask_id:
        start = None
        for job in jobs or []:
            if str(job.get("job_id") or "") == ask_id:
                start = _epoch(job.get("started_at") or "")
                break
        if start is None:
            start = _epoch((view or {}).get("ts") or "")
        if start is not None:
            lines = _originator_since(int(start * 1000), now_ms)
            return (f"the originator's spoken lines since the ask that "
                    f"posed the question ({ask_id})", _fmt_lines(lines))
    lines = [l for l in cs.call_lines(now) if l["who"] == "originator"]
    return ("the originator's spoken lines of the current call",
            _fmt_lines(lines))


def check(root: Optional[Path], claim: Any, question: Any = None, *,
          jobs: Optional[list[dict]] = None,
          create_job: Optional[Callable[..., str]] = None,
          control_session_id: str = "",
          voice_session_id: str = "",
          call: str = "",
          now: Optional[float] = None) -> dict:
    """The tool: {state, say, ask_id, answer} or {error, text}.

    A recorded answer returns at once and starts no ask. Otherwise one
    ask starts through create_job (the same path ask_reflect uses) and
    the answer says both halves: nothing is recorded, reflect is
    checking. No path here records an answer. Every call leaves one row
    in the check log (voice_answer_check_log): here when the result is
    known at once, else when the ask ends. ``call`` names the call in
    that row when there is no voice session (a typed line).
    """
    claim = str(claim or "").strip()
    now = time.time() if now is None else now
    entry = answer_log.pending(now, voice_session_id or call, None, claim,
                               root)
    try:
        out = _check(root, claim, question, entry, jobs=jobs,
                     create_job=create_job,
                     control_session_id=control_session_id,
                     voice_session_id=voice_session_id, now=now)
    except BaseException:
        answer_log.write(entry, "error")
        raise
    if out.get("state") != "checking":
        answer_log.write(entry, "recorded" if out.get("state") == "recorded"
                         else "error")
    return out


def _check(root: Optional[Path], claim: str, question: Any, entry: dict, *,
           jobs: Optional[list[dict]],
           create_job: Optional[Callable[..., str]],
           control_session_id: str, voice_session_id: str,
           now: float) -> dict:
    if not claim:
        return {"error": "bad_call", "text": "Give claim as the "
                "originator's words, word for word."}
    number, item_only = _numbers_named(question, claim)
    info = (voice_item_ref.item_info(root, number)
            if number is not None else None)
    try:
        if item_only and info is not None:
            view = _question(root, info["question"])
        elif item_only and str(question or "").strip():
            view = None            # "item N" never falls back to question N
        else:
            view = resolve(root, question, claim)
    except Q.QuestionError as exc:
        return {"error": exc.code, "text": str(exc)}
    entry["question"] = view["n"] if view is not None else None

    # An action item that has the number (its own answer, its question).
    other = ""                  # what to say about the second record
    if info is not None:
        item_view = _question(root, info["question"])
        same = view is not None and view["n"] == info["question"]
        if info["closed"]:
            say = f"Matched as action item {number}. " + _item_say(info,
                                                                   item_view)
            if view is not None and not same:
                state = "answered" if _is_answered(view) else "not answered"
                say += (f" Question {view['n']} is a different record, "
                        f"{state}: {view['q']}")
            entry["question"] = info["question"]
            return _recorded(say, item_view, "action_item", number,
                             info["outcome"])
        other = _item_say(info, item_view)
        if not _is_answered(view):
            view = item_view or view
            entry["question"] = view["n"] if view is not None else None

    if _is_answered(view):
        say = (Q.render_spoken(view).strip() + " "
               + _delivery_say(view.get("delivery") or {}))
        item = voice_item_ref.item_for_question(root, view["n"])
        if number is not None:
            say = f"Matched as question {view['n']}. " + say
        if item:
            say += f" It backs action item {item}."
        if other and item != number:
            say += f" {other}"
        return _recorded(say, view, "question", item)
    if create_job is None:
        return {"error": "no_ask_path", "text": "The check cannot start "
                "an ask here: no ask path is wired."}
    parts = [FIXED_INSTRUCTION]
    if other:
        parts.append(other)
    if view is not None:
        parts.append(Q.render_block(view).rstrip())
    source, lines = _spoken_lines(root, view, jobs or [], now)
    parts.append(f"Spoken lines ({source}):\n" + (lines or "(none)"))
    parts.append('The originator\'s claim, word for word: "' + claim + '"')
    text = "\n\n".join(parts)
    try:
        ask_id = create_job(control_session_id, text, {
            "via": "server_tool", "voice_session_id": voice_session_id,
            answer_log.JOB_KEY: entry})
    except Exception as exc:  # noqa: BLE001
        return {"error": "ask_failed", "text": f"The check could not "
                f"start: {exc}"}
    about = f" for question {view['n']}" if view is not None else ""
    matched = None if view is None else "question"
    if info is not None:
        about = f" for action item {number}" + (
            f" (question {info['question']})" if info["question"] else "")
        matched = "action_item"
    return {"state": "checking", "matched": matched,
            "say": f"Nothing is recorded{about}, so reflect is checking "
                   "what was said.",
            "ask_id": ask_id, "answer": None}
