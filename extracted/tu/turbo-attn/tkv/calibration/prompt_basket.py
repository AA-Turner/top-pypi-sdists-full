# SPDX-License-Identifier: Apache-2.0
# Copyright 2026 Arbi City (Dmitri Evseev <dmitri.evseev@arbi.city>)
"Builds calibration prompt baskets and defines token-floor helpers."

from __future__ import annotations

from collections.abc import Sequence

import torch

from tkv.config import TKV_FLAGS, tkv_flags

CORPUS: dict[str, list[str]] = {
    "en_code_python": [
        "def merge_sort(arr):\n    if len(arr) <= 1:\n        return arr\n"
        "    mid = len(arr) // 2\n    left = merge_sort(arr[:mid])\n"
        "    right = merge_sort(arr[mid:])\n    result, i, j = [], 0, 0\n"
        "    while i < len(left) and j < len(right):\n"
        "        if left[i] <= right[j]:\n            result.append(left[i]); i += 1\n"
        "        else:\n            result.append(right[j]); j += 1\n"
        "    result.extend(left[i:]); result.extend(right[j:])\n    return result\n\n"
        "def quicksort(arr, lo=0, hi=None):\n    if hi is None: hi = len(arr) - 1\n"
        "    if lo < hi:\n        p = partition(arr, lo, hi)\n"
        "        quicksort(arr, lo, p - 1)\n        quicksort(arr, p + 1, hi)\n    return arr\n",
        "class TrieNode:\n    __slots__ = ('children', 'is_word')\n"
        "    def __init__(self):\n        self.children = {}\n        self.is_word = False\n\n"
        "class Trie:\n    def __init__(self):\n        self.root = TrieNode()\n"
        "    def insert(self, word):\n        node = self.root\n"
        "        for ch in word:\n            if ch not in node.children:\n"
        "                node.children[ch] = TrieNode()\n            node = node.children[ch]\n"
        "        node.is_word = True\n"
        "    def search(self, word):\n        node = self.root\n"
        "        for ch in word:\n            if ch not in node.children: return False\n"
        "            node = node.children[ch]\n        return node.is_word\n",
        "import asyncio\nimport aiohttp\n\nasync def fetch(session, url):\n"
        "    async with session.get(url, timeout=30) as resp:\n"
        "        resp.raise_for_status()\n        return await resp.json()\n\n"
        "async def fetch_all(urls):\n    async with aiohttp.ClientSession() as session:\n"
        "        return await asyncio.gather(*(fetch(session, u) for u in urls), return_exceptions=True)\n\n"
        "if __name__ == '__main__':\n    urls = [f'https://api.example.com/items/{i}' for i in range(100)]\n"
        "    results = asyncio.run(fetch_all(urls))\n    ok = [r for r in results if not isinstance(r, Exception)]\n"
        "    print(f'{len(ok)}/{len(urls)} succeeded')\n",
        "// rust\nuse std::collections::HashMap;\n\nfn word_count(text: &str) -> HashMap<String, usize> {\n"
        "    let mut counts = HashMap::new();\n    for word in text.split_whitespace() {\n"
        "        let key = word.to_lowercase().trim_matches(|c: char| !c.is_alphanumeric()).to_string();\n"
        "        if !key.is_empty() { *counts.entry(key).or_insert(0) += 1; }\n    }\n    counts\n}\n\n"
        "fn top_k(counts: &HashMap<String, usize>, k: usize) -> Vec<(&String, &usize)> {\n"
        "    let mut v: Vec<_> = counts.iter().collect();\n    v.sort_by(|a, b| b.1.cmp(a.1));\n"
        "    v.truncate(k); v\n}\n",
    ],
    "en_wiki_prose": [
        "The Antikythera mechanism is an ancient Greek hand-powered orrery, described as the oldest "
        "known analog computer. It was used to predict astronomical positions and eclipses for "
        "calendar and astrological purposes decades in advance. The mechanism was discovered in 1901 "
        "in the Antikythera shipwreck off the Greek island of Antikythera. The instrument is believed "
        "to have been designed and constructed by Greek scientists and has been variously dated to "
        "between 150 and 100 BC, or, according to a more recent view, to 205 BC. Its remains were "
        "found as one lump, later separated into three main fragments which are now divided into 82 "
        "separate fragments after conservation efforts. Four of these fragments contain gears, while "
        "inscriptions are found on many others.",
        "The Bauhaus, founded by Walter Gropius in Weimar in 1919, was a German art school operational "
        "from 1919 to 1933 that combined crafts and the fine arts. The school became famous for its "
        "approach to design, which attempted to unify individual artistic vision with the principles "
        "of mass production. The Bauhaus had a profound influence on subsequent developments in art, "
        "architecture, graphic design, interior design, industrial design, and typography. The school "
        "existed in three German cities: Weimar (1919-1925), Dessau (1925-1932), and Berlin "
        "(1932-1933), under three different architect-directors: Walter Gropius (1919-1928), Hannes "
        "Meyer (1928-1930), and Ludwig Mies van der Rohe (1930-1933).",
        "Photosynthesis is a process used by plants and other organisms to convert light energy, "
        "normally from the Sun, into chemical energy that can later be released to fuel the organism's "
        "activities. This chemical energy is stored in carbohydrate molecules, such as sugars, which "
        "are synthesised from carbon dioxide and water. In most cases, oxygen is also released as a "
        "by-product. Most plants, algae, and cyanobacteria perform photosynthesis; such organisms are "
        "called photoautotrophs. Photosynthesis is largely responsible for producing and maintaining "
        "the oxygen content of the Earth's atmosphere, and supplies most of the energy necessary for "
        "life on Earth.",
        "The Treaty of Westphalia is the collective name for two peace treaties signed in October 1648 "
        "in the Westphalian cities of Osnabruck and Munster. They ended the Thirty Years' War (1618 "
        "to 1648) and brought peace to the Holy Roman Empire, closing a calamitous period of European "
        "history that killed approximately eight million people. Scholars have identified Westphalia "
        "as the beginning of the modern international system, in which external powers should avoid "
        "interfering in another country's domestic affairs.",
    ],
    "en_math_reasoning": [
        "Question: A car travels from town A to town B at an average speed of 60 km/h. On the return "
        "trip, due to heavier traffic, it travels at 40 km/h. What is the average speed for the entire "
        "round trip?\n\nSolution: Let the distance from A to B be d km. Time from A to B is d/60 hours; "
        "time from B to A is d/40 hours. Total distance is 2d. Total time is d/60 + d/40 = "
        "(2d + 3d) / 120 = 5d/120 = d/24. Average speed is 2d / (d/24) = 48 km/h. Note that this is "
        "the harmonic mean of 60 and 40, not the arithmetic mean of 50, because we spent more time "
        "at the slower speed.",
        "Theorem: For any prime p > 2, p^2 - 1 is divisible by 24.\n\nProof: We must show 24 | p^2 - 1 "
        "where p is an odd prime greater than 2. Write p^2 - 1 = (p-1)(p+1). Since p is odd, both p-1 "
        "and p+1 are even, and one of them is divisible by 4. So 8 | (p-1)(p+1). Among any three "
        "consecutive integers p-1, p, p+1, exactly one is divisible by 3. Since p > 3 is prime, p is "
        "not divisible by 3, so 3 divides either p-1 or p+1. Hence 3 | (p-1)(p+1). Since gcd(3, 8) = 1, "
        "24 = 3 * 8 divides (p-1)(p+1) = p^2 - 1.",
        "Compute: lim_{x -> 0} (sin(x) - x) / x^3.\n\nSolution: Use the Taylor series sin(x) = "
        "x - x^3/6 + x^5/120 - O(x^7). Then sin(x) - x = -x^3/6 + x^5/120 - O(x^7), so "
        "(sin(x) - x)/x^3 = -1/6 + x^2/120 - O(x^4). As x -> 0, the limit is -1/6. As a sanity check, "
        "apply L'Hopital three times: first gives (cos(x) - 1)/(3x^2), then -sin(x)/(6x), then "
        "-cos(x)/6 -> -1/6.",
        "Problem: 12 people sit at a round table. In how many ways can they be seated if two specific "
        "people, Alice and Bob, must not sit next to each other?\n\nSolution: Around a round table, "
        "the number of distinct seatings of n people (where rotations are considered identical) is "
        "(n-1)!. So total without restriction is 11! = 39916800. Count seatings WHERE Alice and Bob "
        "sit together: treat them as a single block; we now have 11 entities around a round table, "
        "giving 10! = 3628800 arrangements; the block can be Alice-Bob or Bob-Alice, so multiply by "
        "2 to get 7257600. Answer: 11! - 2 * 10! = 39916800 - 7257600 = 32659200.",
    ],
    "en_agentic_toolcall": [
        "<system>You are a research assistant with access to web_search, fetch_url, and "
        "summarize tools. Answer the user's question with citations.</system>\n"
        "<user>What were the main findings of the 2024 IPCC synthesis report on tropical glacier "
        "retreat?</user>\n<assistant>I'll search for the relevant section.</assistant>\n"
        "<tool_call name='web_search'>{'query': 'IPCC 2024 synthesis report tropical glacier retreat'}"
        "</tool_call>\n<tool_result>3 results: (1) ipcc.ch/report/ar6/syr - 'Tropical glaciers in the "
        "Andes and East Africa lost 30-50% of their mass between 1990 and 2020' (2) nature.com/articles "
        "- 'Most low-altitude tropical glaciers projected to disappear by 2050 even under SSP1-1.9' "
        "(3) science.org/doi - 'High-altitude Himalayan glaciers show slower retreat but accelerating "
        "after 2015'.</tool_result>\n<assistant>Let me fetch the IPCC source for the precise "
        "figures.</assistant>\n<tool_call name='fetch_url'>{'url': 'ipcc.ch/report/ar6/syr', "
        "'section': 'cryosphere'}</tool_call>\n",
        "<system>You are a coding agent. You have file_read, file_write, run_tests, and git tools.</system>\n"
        "<user>The test_user_login test is failing in CI but passes locally. Find the cause and fix it.</user>\n"
        "<assistant>Let me start by looking at the failing test and recent changes.</assistant>\n"
        "<tool_call name='git'>{'cmd': 'log --oneline -10 tests/test_user_login.py'}</tool_call>\n"
        "<tool_result>3 commits: a4b2c1 'add timeout assertion' (2 days ago); b3d2e1 'refactor login "
        "to use new auth helper' (3 days ago); c5e6f2 'parametrize against staging URL' (5 days "
        "ago).</tool_result>\n<assistant>The timeout assertion is the most recent change. Let me read "
        "it.</assistant>\n<tool_call name='file_read'>{'path': 'tests/test_user_login.py', "
        "'lines': '40-80'}</tool_call>\n<tool_result>def test_user_login_timeout():\n    client = "
        "LoginClient(timeout=2.0)\n    start = time.monotonic()\n    with pytest.raises(TimeoutError):\n"
        "        client.login('user', 'pass')\n    assert time.monotonic() - start < 2.5\n</tool_result>\n",
        "<system>You have shell, http_get, and json_parse tools. Operate in the sandbox.</system>\n"
        "<user>Check whether our weather API is healthy and report.</user>\n"
        "<tool_call name='http_get'>{'url': 'https://api.weather.internal/health'}</tool_call>\n"
        "<tool_result>HTTP 200, body={'status':'degraded','uptime_s':86412,'dependencies':"
        "{'postgres':'ok','redis':'down','noaa_proxy':'ok'}}</tool_result>\n<assistant>Status is "
        "degraded due to Redis. Let me confirm which Redis node.</assistant>\n"
        "<tool_call name='shell'>{'cmd': 'redis-cli -h cache-01.internal ping'}</tool_call>\n"
        "<tool_result>Could not connect: timeout after 5s</tool_result>\n<tool_call name='shell'>"
        "{'cmd': 'redis-cli -h cache-02.internal ping'}</tool_call>\n<tool_result>PONG</tool_result>\n"
        "<assistant>cache-01 is unreachable, cache-02 is healthy. The API likely fails reads but "
        "writes still work via cache-02.</assistant>\n",
        "<system>You are an SQL assistant with query and explain tools. Read-only access.</system>\n"
        "<user>Why are orders from EU customers showing up with USD amounts in the dashboard?</user>\n"
        "<tool_call name='query'>{'sql': \"SELECT region, currency, count(*) FROM orders WHERE "
        "created_at > now() - interval '7 days' GROUP BY 1,2 ORDER BY 3 DESC LIMIT 20\"}</tool_call>\n"
        "<tool_result>region|currency|count\nEU|USD|142\nEU|EUR|891\nUS|USD|1204\nAPAC|USD|201\n"
        "APAC|JPY|78</tool_result>\n<assistant>142 EU orders are USD-denominated. Let me check if "
        "those have a fallback flag set.</assistant>\n<tool_call name='query'>{'sql': \"SELECT "
        "currency_fallback_reason, count(*) FROM orders WHERE region='EU' AND currency='USD' AND "
        "created_at > now() - interval '7 days' GROUP BY 1\"}</tool_call>\n",
    ],
    "zh_prose": [
        "中文是世界上使用人数最多的语言之一，主要在中国大陆、台湾、香港、澳门以及全球华人社区使用。"
        "汉字是中文的书写系统，是世界上仍在使用的最古老的文字系统之一，距今已有三千多年的历史。"
        "汉字的发展经历了甲骨文、金文、小篆、隶书、楷书等多个阶段。现代汉字主要分为简体字和繁体字两种"
        "书写形式。简体字由中华人民共和国在二十世纪五十年代推行，旨在降低识字门槛、提高书写效率；"
        "繁体字则继续在台湾、香港、澳门以及部分海外华人社区使用，保留了传统汉字的字形和文化内涵。",
        "茶文化在中国有着悠久的历史，可以追溯到神农时代。相传神农尝百草时，每日遇七十二毒，得茶而解之。"
        "唐代陆羽撰写的《茶经》是世界上第一部系统论述茶的著作，对茶的种植、制作、品饮等方面都有详细记载。"
        "中国茶大致可以分为绿茶、红茶、乌龙茶、白茶、黄茶、黑茶六大类。每一类茶都有其独特的制作工艺"
        "和品味特点。绿茶以杭州龙井、苏州碧螺春为代表；红茶以安徽祁门红茶、福建正山小种闻名；"
        "乌龙茶则以福建武夷岩茶、安溪铁观音最为著名。",
        "宋代是中国历史上经济文化高度繁荣的时期。在这个时期，活字印刷术、指南针、火药等重大发明相继出现，"
        "对世界文明产生了深远的影响。北宋的汴京（今河南开封）和南宋的临安（今浙江杭州）都是当时世界上"
        "最繁华的城市。宋代的科技、文学、艺术、哲学都达到了一个新的高峰。著名的文学家有苏轼、"
        "辛弃疾、李清照等；著名的科学家有沈括、苏颂等；著名的哲学家有程颢、程颐、朱熹等。",
        "中国的传统节日丰富多彩，每个节日都有其独特的文化内涵和庆祝方式。春节是最重要的传统节日，"
        "通常在农历正月初一，家人团聚、贴春联、放鞭炮、吃年夜饭、给压岁钱是常见的习俗。"
        "元宵节在正月十五，人们赏花灯、吃汤圆、猜灯谜。清明节是祭祖扫墓的日子，也是踏青郊游的好时节。"
        "端午节在农历五月初五，纪念战国时期的爱国诗人屈原，有吃粽子、赛龙舟、挂艾草的习俗。"
        "中秋节在农历八月十五，赏月、吃月饼、团圆是这个节日的核心主题。",
    ],
    "fr_prose": [
        "La Revolution francaise, qui debuta en 1789, marque une rupture decisive dans l'histoire de "
        "la France et de l'Europe. Elle mit fin a la monarchie absolue, abolit les privileges "
        "feodaux, et proclama la Declaration des droits de l'homme et du citoyen le 26 aout 1789. "
        "Cette declaration, inspiree des idees des Lumieres et de la Revolution americaine, posait "
        "les principes de liberte, d'egalite, et de fraternite qui allaient irriguer toute la pensee "
        "politique moderne. Le processus revolutionnaire se prolongea durant plus d'une decennie, "
        "traversant plusieurs phases successives: monarchie constitutionnelle, Republique jacobine, "
        "Terreur, reaction thermidorienne, et finalement le Consulat puis l'Empire napoleonien.",
        "L'impressionnisme est un mouvement pictural ne en France dans la seconde moitie du XIXe "
        "siecle. Le terme fut utilise pour la premiere fois de maniere ironique par le critique "
        "Louis Leroy en 1874, a propos du tableau Impression, soleil levant de Claude Monet. Les "
        "impressionnistes cherchent a capturer la fugacite de la lumiere et de l'atmosphere plutot "
        "qu'a reproduire fidelement la realite objective. Leurs touches rapides, leurs couleurs "
        "claires juxtaposees, et leur predilection pour les scenes de la vie moderne et les paysages "
        "en plein air constituent une rupture radicale avec l'academisme. Parmi les figures "
        "majeures du mouvement, on compte Claude Monet, Pierre-Auguste Renoir, Edgar Degas, et "
        "Camille Pissarro.",
        "La cuisine francaise est reputee mondialement pour sa diversite regionale et son raffinement. "
        "Chaque region possede ses specialites: la bouillabaisse de Marseille, le cassoulet du "
        "Sud-Ouest, la choucroute alsacienne, la galette bretonne, le coq au vin bourguignon. "
        "L'art du fromage occupe une place centrale; on dit qu'il existe en France un fromage "
        "different pour chaque jour de l'annee. Le vin, indissociable de la gastronomie francaise, "
        "se decline en regions celebres: Bordeaux, Bourgogne, Champagne, Vallee du Rhone, Loire, "
        "Alsace. La gastronomie francaise a ete inscrite en 2010 au patrimoine culturel immateriel "
        "de l'humanite par l'UNESCO, reconnaissance de son role social et culturel singulier.",
        "Le Concorde, avion supersonique de transport civil, effectua son premier vol commercial le "
        "21 janvier 1976. Resultat d'une cooperation entre la France et le Royaume-Uni, il pouvait "
        "transporter une centaine de passagers a deux fois la vitesse du son, reduisant le trajet "
        "Paris-New York a environ trois heures et demie. Malgre cette prouesse technique, le "
        "programme connut de graves difficultes economiques: la consommation de carburant etait "
        "considerable, les nuisances sonores limitaient les routes accessibles, et seulement vingt "
        "exemplaires furent construits. L'accident de Gonesse en juillet 2000, dans lequel "
        "perirent 113 personnes, marqua le debut de la fin: les vols commerciaux cesserent en "
        "octobre 2003.",
    ],
    "en_drafting": [
        "Subject: Project Status Update — Q3 Milestones\n\nHi team,\n\nWanted to "
        "give everyone a quick read on where we stand against the Q3 milestones we "
        "agreed on in July. The migration of the analytics pipeline is largely "
        "done — we cut over the last two services on Tuesday and have seen no "
        "regressions in the dashboards. The one outstanding item is the export "
        "endpoint, which is still pending the security review.\n\nOn the model side, "
        "we shipped the v3.2 calibration on the small model and have early "
        "results on the 27B sweep. The numbers look encouraging but I'd rather "
        "wait until we have the held-out validation before declaring victory.\n\n"
        "Let me know if anything here is unclear or if you want a deeper sync.\n\n"
        "Thanks,\n"
        "Alex",
        "Dear Ms. Hernandez,\n\nThank you for taking the time to speak with me "
        "last Thursday about the senior engineer position on your platform team. "
        "I came away from our conversation even more excited about the work you "
        "described — particularly the migration to a streaming-first ingest "
        "architecture, which closely parallels a project I led at my previous "
        "company.\n\nAs we discussed, I'm attaching a brief writeup of the design "
        "tradeoffs we navigated there. The most relevant section is probably "
        "the discussion of backpressure handling under burst load, which mirrors "
        "the concerns you raised about your peak-traffic windows.\n\nI'd welcome the "
        "opportunity to continue the conversation. Please let me know what works "
        "for your schedule.\n\nWarm regards,\nJordan Pierce",
        "The morning light came in slanted through the kitchen window, "
        "catching the steam from her coffee in ribbons that twisted and "
        "dissolved before they reached the ceiling. She had been awake for an "
        "hour already, but the house felt as though it were still sleeping — the "
        "floorboards quiet, the dog curled by the radiator, the cat invisible "
        "somewhere upstairs. She liked these mornings best. Later there would "
        "be the children, the calls, the small avalanches of obligation that "
        "made up the rest of the day. For now, though, there was only the coffee "
        "and the light and the certainty that nothing yet had been spoiled.",
        "Product Brief: Adaptive Bitrate Streaming for Low-Bandwidth Markets\n\n"
        "Problem: Users in our top-three growth markets (Indonesia, Nigeria, "
        "Brazil) experience an average of 4.2 buffering events per video session, "
        "compared to 0.3 in our mature markets. Internal data shows roughly "
        "thirty percent of these users abandon the session within two buffering "
        "events.\n\nProposed Solution: Implement an adaptive bitrate selector that "
        "starts at the lowest quality tier and steps up only after sustained "
        "throughput is observed. This trades initial visual quality for "
        "playback continuity — a tradeoff users in these markets have signaled "
        "strongly in qualitative research.\n\nMetric: Reduce per-session buffering "
        "events by 60% in the target markets, measured over a 30-day post-launch "
        "window.",
    ],
    "en_legal_formal": [
        "THIS AGREEMENT is entered into as of the Effective Date set forth "
        "in the preamble above, by and between the parties identified "
        "therein, and shall be governed by and construed in accordance "
        "with the laws of the State of Delaware, without regard to its "
        "conflict-of-laws principles. Each party hereby irrevocably "
        "submits to the exclusive jurisdiction of the state and federal "
        "courts located within the County of New Castle for the purpose "
        "of any action or proceeding arising out of or relating to this "
        "Agreement.",
        "Notwithstanding anything to the contrary contained herein, in "
        "the event that any provision of this Agreement is held by a "
        "court of competent jurisdiction to be invalid, unlawful, void, "
        "or unenforceable to any extent, such provision shall be severed "
        "from the remaining provisions of this Agreement, which shall "
        "continue in full force and effect to the fullest extent "
        "permitted by applicable law, and the parties shall negotiate in "
        "good faith a substitute provision that most nearly approximates "
        "the intent and economic effect of the severed provision.",
        "The Indemnifying Party shall defend, indemnify, and hold "
        "harmless the Indemnified Party, its affiliates, and their "
        "respective officers, directors, employees, agents, successors, "
        "and assigns, from and against any and all losses, damages, "
        "liabilities, costs, and expenses, including reasonable "
        "attorneys' fees and disbursements, arising out of or resulting "
        "from any third-party claim alleging that the use of the "
        "Licensed Materials infringes any patent, copyright, trademark, "
        "or other intellectual property right of such third party.",
        "WHEREAS, the Disclosing Party possesses certain confidential "
        "and proprietary information relating to its business, "
        "operations, products, services, customers, and technical "
        'know-how (the "Confidential Information"); and WHEREAS, the '
        "Receiving Party desires to receive such Confidential Information "
        "solely for the purpose of evaluating a potential business "
        "relationship between the parties; NOW, THEREFORE, in "
        "consideration of the mutual covenants set forth herein, the "
        "parties agree as follows.",
    ],
    "es_prose": [
        "La sierra de Guadarrama se extiende a lo largo de la frontera "
        "entre las provincias de Madrid y Segovia. Sus picos más altos "
        "superan los dos mil metros y permanecen cubiertos de nieve "
        "durante gran parte del invierno. La vegetación cambia con la "
        "altitud: encinas en las faldas, pinos silvestres en las "
        "laderas medias y matorrales alpinos en las cumbres.",
        "El descubrimiento del bosón de Higgs en el CERN en 2012 confirmó "
        "una predicción teórica formulada casi cinco décadas antes. El "
        "mecanismo explica por qué las partículas elementales adquieren "
        "masa al interactuar con el campo de Higgs. Las colisiones de "
        "protones a alta energía generaron las firmas características "
        "que los detectores ATLAS y CMS identificaron de manera "
        "independiente.",
        "La cocina mediterránea destaca por el uso generoso de aceite de "
        "oliva, legumbres, hortalizas frescas y pescado. Estudios "
        "epidemiológicos han correlacionado este patrón alimentario con "
        "menor incidencia de enfermedades cardiovasculares. Sin embargo, "
        "los efectos atribuidos solamente a la dieta son difíciles de "
        "separar de otros factores culturales como la siesta o las "
        "comidas en compañía.",
        "Un algoritmo de planificación dinámica recalcula la ruta óptima "
        "cada vez que recibe nueva información sobre el estado del "
        "tráfico. La función de coste pondera el tiempo estimado, la "
        "distancia y la probabilidad de incidentes. Cuando el cambio "
        "supera un umbral, el sistema notifica al conductor y propone "
        "un desvío alternativo.",
    ],
    "de_prose": [
        "Die Hochgeschwindigkeitszüge der ICE-Flotte verbinden die "
        "wichtigsten deutschen Städte mit Geschwindigkeiten von bis zu "
        "dreihundert Kilometern pro Stunde. Auf der Neubaustrecke "
        "Köln–Rhein/Main verkürzt sich die Fahrzeit zwischen den beiden "
        "Metropolen erheblich. Die Trassen sind so trassiert, dass enge "
        "Kurvenradien vermieden werden, was den Komfort erhöht und "
        "Verschleiß an Rad und Schiene reduziert.",
        "Bei der Quantenverschränkung verhalten sich zwei Teilchen so, "
        "als wären sie ein einziges System, unabhängig von der "
        "räumlichen Trennung. Eine Messung am einen Teilchen legt "
        "augenblicklich den Zustand des anderen fest. Diese Eigenschaft "
        "widerspricht der klassischen Lokalität und bildet die Grundlage "
        "moderner Quantenkommunikationsprotokolle.",
        "Die Energiewende erfordert nicht nur den Ausbau erneuerbarer "
        "Quellen, sondern auch eine grundlegende Neugestaltung der "
        "Netzinfrastruktur. Speicherlösungen müssen die schwankende "
        "Einspeisung aus Wind und Sonne ausgleichen. Wasserstoff gilt "
        "als vielversprechender Energieträger für industrielle Prozesse, "
        "die sich nicht direkt elektrifizieren lassen.",
        "Ein modernes Compiler-Backend führt mehrere Optimierungsschritte "
        "in einer festgelegten Reihenfolge durch: Konstantenfaltung, "
        "Schleifenentrollung, Inlining geeigneter Funktionen und "
        "schließlich Registerzuweisung. Die Wahl der Heuristiken "
        "entscheidet darüber, ob der erzeugte Maschinencode die "
        "tatsächliche Rechenleistung der Zielhardware ausnutzt.",
    ],
    "ja_prose": [
        "京都の夏は盆地特有の蒸し暑さで知られている。鴨川沿いの納涼床は、"
        "五月から九月にかけて多くの料理店が川面に張り出して営業する。"
        "夕暮れになると東山に夕日が落ち、街全体が橙色に染まる時刻に、"
        "観光客と地元の人々が川辺に集まり始める。",
        "深層学習モデルは、入力データから自動的に特徴を抽出する点で従来の機械学習と異なる。"
        "畳み込み層は画像の局所的なパターンを捉え、それを段階的により抽象的な表現へと"
        "変換していく。最終層では分類や回帰といった具体的なタスクに応じた出力を生成する。"
        "学習には大量の計算資源と注釈付きデータが必要となる。",
        "和食における出汁は、料理の輪郭を決定づける基礎である。昆布と鰹節を組み合わせる"
        "一番出汁は、清澄でありながら旨味成分のグルタミン酸とイノシン酸が相乗的に働くため、"
        "塩分を控えても満足感のある味わいになる。家庭料理では、煮干しや椎茸を加えて"
        "用途に応じた風味を引き出すこともある。",
        "明治時代の鉄道網の拡張は、地方経済の構造を大きく変えた。それまで陸上輸送に頼っていた"
        "農産物や工業製品が、短時間で大都市の市場へ届けられるようになった。同時に、人々の"
        "移動も容易になり、教育や就業の機会が広がった。一方で在来の宿場町は急速に衰退し、"
        "新興の駅前商業地に取って代わられていった。",
    ],
    "ru_prose": [
        "Уральские горы образуют естественную границу между Европой и "
        "Азией, протягиваясь почти на две с половиной тысячи километров "
        "с севера на юг. Геологически они относятся к древнейшим "
        "складчатым структурам планеты, формирование которых "
        "завершилось ещё в палеозойскую эру. Богатые залежи железной "
        "руды, меди и драгоценных камней предопределили промышленное "
        "развитие региона.",
        "Алгоритм быстрой сортировки в среднем работает за время "
        "порядка n log n, однако в худшем случае его сложность "
        "достигает n в квадрате. Выбор опорного элемента критически "
        "влияет на производительность: использование медианы трёх "
        "элементов существенно снижает вероятность вырожденного "
        "разбиения и стабилизирует поведение алгоритма на "
        "частично отсортированных входных данных.",
        "Чайковский писал свою Шестую симфонию в последние месяцы "
        "жизни, и многие исследователи усматривают в ней предчувствие "
        "близкой смерти. Финал, вопреки симфонической традиции, "
        "представляет собой медленный и скорбный Adagio lamentoso, "
        "оставляющий слушателя в состоянии глубокой меланхолии. "
        "Премьера состоялась всего за девять дней до кончины "
        "композитора в октябре тысяча восемьсот девяносто третьего года.",
        "Квантовая криптография использует фундаментальные свойства "
        "квантовой механики для обмена ключами таким образом, что "
        "любая попытка перехвата неизбежно оставляет следы. Протокол "
        "BB84, предложенный в восьмидесятых годах, опирается на "
        "невозможность одновременного измерения двух некоммутирующих "
        "наблюдаемых. На практике системы квантового распределения "
        "ключей уже развёрнуты на расстояниях в сотни километров.",
    ],
}


# Calibration basket = the SIX in-distribution domains the production codec
# is tuned on. This set, in this order, is the canonical basket; the
# jitter fingerprint stamped into the bundle pins it for reproducibility.
#
# Do NOT use tuple(CORPUS.keys()): CORPUS also holds es/de/ja/ru/drafting/
# legal_formal, which are held-outs for drift_across_domains validation.
# Including them in the calibration default (a) contaminates the in-dist/OOD
# split — tuning on data we test against — and (b) changes the basket, which
# breaks reproducibility of the bundle's drift numbers.
DEFAULT_DOMAINS: tuple[str, ...] = (
    "en_code_python",
    "en_wiki_prose",
    "en_math_reasoning",
    "en_agentic_toolcall",
    "zh_prose",
    "fr_prose",
)


# Production-mix sampling weights. English-dominant, with sprinkles of
# the major non-English languages we care about. The
# solver uses these counts by default — calibrating against the query
# distribution we actually expect to serve, not an equal-weight
# universal recipe. Override at call sites by passing ``domain_counts=``
# to ``build_balanced_basket``.
DOMAIN_COUNTS: dict[str, int] = {
    # English
    "en_code_python": 2,
    "en_wiki_prose": 2,
    "en_math_reasoning": 2,
    "en_agentic_toolcall": 2,
    "en_drafting": 2,
    "en_legal_formal": 2,
    # Non-English — representative coverage, not equal
    "zh_prose": 1,
    "fr_prose": 1,
    "es_prose": 1,
    "de_prose": 1,
    "ja_prose": 1,
    "ru_prose": 1,
}


# ─── Out-of-distribution validation corpus ──────────────────────────────
#
# Held-out domains the solver has NEVER been calibrated on. Used by
# scripts/drift_across_domains.py --ood to measure generalisation.
#
# These held-outs cover dimensions NOT in CORPUS:
#   * scripts: Arabic (RTL, abjad), Korean (Hangul block)
#   * English register: creative poetry (compressed, unusual bigram
#     statistics) and scientific/academic prose (highly formal, dense
#     terminology)
#
# Held out intentionally because they stress generalisation:
#   - Arabic for non-Latin RTL scripts
#   - Korean for syllabic-block Hangul (different from Japanese
#     kanji/kana even though both are East Asian)
#   - Creative poetry for unusual stylistic patterns
#   - Scientific for dense terminology that exercises rare-token tail
OOD_CORPUS: dict[str, list[str]] = {
    "en_creative_poetry": [
        "I stood on the bridge at midnight,\nAs the clocks were striking the "
        "hour,\nAnd the moon rose o'er the city,\nBehind the dark church-tower.\n\n"
        "I saw her bright reflection\nIn the waters under me,\nLike a golden goblet "
        "falling\nAnd sinking into the sea.\n\nAnd far in the hazy distance\nOf "
        "that lovely night in June,\nThe blaze of the flaming furnace\nGleamed "
        "redder than the moon.\n\nAmong the long, black rafters\nThe wavering "
        "shadows lay,\nAnd the current that came from the ocean\nSeemed to lift "
        "and bear them away.\n",
        "The fog comes\non little cat feet.\n\nIt sits looking\nover harbour and "
        "city\non silent haunches\nand then moves on.\n\n— — —\n\nBetween my "
        "finger and my thumb\nThe squat pen rests; snug as a gun.\n\nUnder my "
        "window, a clean rasping sound\nWhen the spade sinks into gravelly ground:\n"
        "My father, digging. I look down\n\nTill his straining rump among the "
        "flowerbeds\nBends low, comes up twenty years away\nStooping in rhythm "
        "through potato drills\nWhere he was digging.\n\nThe coarse boot nestled "
        "on the lug, the shaft\nAgainst the inside knee was levered firmly.\n",
        "Whose woods these are I think I know.\nHis house is in the village "
        "though;\nHe will not see me stopping here\nTo watch his woods fill up "
        "with snow.\n\nMy little horse must think it queer\nTo stop without a "
        "farmhouse near\nBetween the woods and frozen lake\nThe darkest evening "
        "of the year.\n\nHe gives his harness bells a shake\nTo ask if there is "
        "some mistake.\nThe only other sound's the sweep\nOf easy wind and downy "
        "flake.\n\nThe woods are lovely, dark, and deep,\nBut I have promises to "
        "keep,\nAnd miles to go before I sleep,\nAnd miles to go before I sleep.\n",
        "Do not go gentle into that good night,\nOld age should burn and rave at "
        "close of day;\nRage, rage against the dying of the light.\n\nThough wise "
        "men at their end know dark is right,\nBecause their words had forked no "
        "lightning they\nDo not go gentle into that good night.\n\nGood men, the "
        "last wave by, crying how bright\nTheir frail deeds might have danced in "
        "a green bay,\nRage, rage against the dying of the light.\n\nWild men "
        "who caught and sang the sun in flight,\nAnd learn, too late, they "
        "grieved it on its way,\nDo not go gentle into that good night.\n",
    ],
    "en_scientific": [
        "The mechanism by which CRISPR-Cas9 introduces double-strand breaks at "
        "targeted genomic loci has been extensively characterized, yet the "
        "downstream repair pathway choice — non-homologous end joining versus "
        "homology-directed repair — remains incompletely understood. Recent "
        "single-cell sequencing studies have implicated cell-cycle phase as a "
        "dominant determinant, with HDR favored in S/G2 cells and NHEJ "
        "predominating in G1. The functional consequences of this bias for "
        "therapeutic editing applications, particularly in post-mitotic tissues, "
        "warrant further investigation.",
        "We report a phase II randomized controlled trial of compound X in "
        "patients with treatment-refractory hypertension (n=347, mean age 58.3 "
        "± 9.2 years, 52% female). After 12 weeks, the active arm showed a "
        "mean systolic blood pressure reduction of 14.7 mmHg (95% CI: 11.2-18.2) "
        "compared with 4.1 mmHg (95% CI: 1.8-6.4) in the placebo arm (p<0.001). "
        "No serious adverse events were attributed to the study drug. These "
        "findings support the advancement of compound X to phase III evaluation "
        "in this difficult-to-treat patient population.",
        "Transformer-based architectures have demonstrated remarkable scaling "
        "properties on natural language tasks, with empirically observed "
        "power-law relationships between loss and parameter count, dataset "
        "size, and compute budget. Recent work has extended these scaling "
        "laws to inference-time compute, showing that allowing the model to "
        "generate intermediate reasoning steps improves accuracy on tasks "
        "requiring multi-step inference. However, the optimal allocation of "
        "compute across training and inference remains an open question, with "
        "significant implications for the economics of deployed systems.",
        "The discovery of gravitational waves by the LIGO-Virgo collaboration "
        "in 2015 inaugurated a new observational window onto astrophysical "
        "phenomena that are inaccessible to electromagnetic observation. The "
        "subsequent detection of a binary neutron star merger in 2017, "
        "accompanied by counterpart observations across the electromagnetic "
        "spectrum, confirmed the multi-messenger paradigm and constrained "
        "fundamental quantities including the Hubble constant. Planned "
        "third-generation detectors are expected to extend the observable "
        "horizon by two orders of magnitude.",
    ],
    "ar_prose": [
        "تعد مدينة الإسكندرية من أعرق المدن المصرية، إذ أسسها الإسكندر الأكبر "
        "في القرن الرابع قبل الميلاد لتصبح عاصمة الدولة البطلمية ومركزاً "
        "للحضارة الهلنستية في حوض البحر المتوسط. ضمت المدينة في عصرها الذهبي "
        "أعظم مكتبة عرفها العالم القديم، وكانت موطناً لعلماء بارزين مثل "
        "إقليدس وإراتوستينس وبطليموس. لا تزال آثار المدينة القديمة تكتشف "
        "حتى اليوم تحت مياه الميناء الشرقي.",
        "تعتمد خوارزميات التعلم العميق على شبكات عصبية متعددة الطبقات تقوم "
        "باستخراج تمثيلات هرمية من البيانات المدخلة. تبدأ الطبقات الأولى "
        "بالتقاط أنماط بسيطة كالحواف والملامح الأساسية، ثم تنتقل الطبقات "
        "اللاحقة إلى تمثيلات أكثر تجريداً تربط هذه الملامح في كائنات ومفاهيم "
        "ذات دلالة. وقد أحدثت هذه المقاربة ثورة في معالجة الصور والنصوص "
        "والصوت خلال العقد الماضي.",
        "يشكل الاقتصاد القائم على المعرفة تحدياً متزايداً للنماذج التعليمية "
        "التقليدية، التي صممت أساساً لتلبية احتياجات مجتمع صناعي. تتطلب "
        "المهن الناشئة قدرات تحليلية ومرونة في التعلم المستمر، أكثر من "
        "الاعتماد على حفظ المعلومات. لذا فإن إصلاح المناهج وأساليب التقييم "
        "أصبح ضرورة استراتيجية في كثير من الدول التي تسعى للتنافس في "
        "الاقتصاد الرقمي.",
        "تتميز الموسيقى الأندلسية بنظامها المقامي الفريد الذي يجمع بين "
        "التراثين العربي والإسباني خلال قرون من التعايش الثقافي في "
        "الأندلس. تعتمد المؤلفات على سلسلة من الإيقاعات المتدرجة تسمى "
        "النوبة، تبدأ بمقدمة بطيئة وتنتهي بقطعات سريعة الإيقاع. لا يزال "
        "هذا التراث حياً في المغرب والجزائر وتونس، حيث تحتفظ المدارس "
        "الموسيقية برصيد ضخم من القصائد والألحان.",
    ],
    "ko_prose": [
        "한국의 사계절은 뚜렷한 기후 변화를 보여주며 농업과 생활 양식에 깊은 영향을 미쳐 왔다. "
        "봄에는 산과 들이 진달래와 개나리로 뒤덮이고, 여름에는 장마와 무더위가 이어진다. "
        "가을에는 단풍이 전국을 물들이며, 겨울이면 한반도 북부와 산악 지대에 폭설이 내린다. "
        "이러한 계절 변화는 한식의 발효 문화와 김장 풍습 같은 독특한 전통을 형성하는 데 기여했다.",
        "양자 컴퓨팅은 고전 컴퓨터가 처리하기 어려운 특정 문제들을 효율적으로 해결할 가능성을 "
        "제시한다. 큐비트는 중첩 상태를 활용해 동시에 여러 계산을 수행할 수 있으며, 얽힘 "
        "현상은 큐비트 간 상관관계를 형성한다. 그러나 현재 기술 수준에서는 양자 오류 정정과 "
        "디코히어런스 문제가 실용화의 가장 큰 장벽으로 남아 있다. 학계와 산업계는 다양한 "
        "물리적 구현 방식을 연구하고 있다.",
        "조선 후기 실학 사상은 성리학의 추상적 논의에서 벗어나 현실 문제 해결에 관심을 "
        "두었다. 정약용, 박제가, 박지원 등은 농업 생산성 향상, 상공업 진흥, 신분 제도 "
        "개혁 등을 주장하며 사회 전반에 걸친 변화를 모색했다. 이들의 저작은 당대에 충분히 "
        "수용되지 못했지만, 후대 근대화 운동에 중요한 사상적 자원을 제공했다는 평가를 "
        "받는다.",
        "한국 영화 산업은 1990년대 후반부터 폭발적으로 성장했다. 시장 개방과 함께 자본이 "
        "유입되었고, 동시에 독립 영화 운동이 다양한 작가주의적 작품을 배출했다. 봉준호, "
        "박찬욱, 이창동 같은 감독들은 국제 영화제에서 주목받으며 한국 영화의 위상을 끌어올렸다. "
        "최근에는 스트리밍 플랫폼을 통한 글로벌 유통이 또 다른 도약의 계기가 되고 있다.",
    ],
}


OOD_DOMAINS: tuple[str, ...] = tuple(OOD_CORPUS.keys())


# ─── REAL-CORPUS unique/pooled-token floor ──────────────────────────────
# Minimum UNIQUE real-token positions for a usable bundle. Lloyd fits on the
# tokens POOLED across the whole basket, so this one number is the floor every
# calibration entry point measures itself against: build_balanced_basket's
# fail-loud uniqueness gate here, and calibrate_centroids' K=8 tail-coverage
# guard (which owns the rationale). The flag registry holds the value; this
# mirrors its default so the constant and the env knob cannot disagree.
MIN_UNIQUE_TOKENS: int = int(TKV_FLAGS["calib_min_unique_tokens"].default)

#: Multiple of the floor a PRODUCTION bundle's pooled corpus carries. The floor
#: is the hard minimum — at it, the 8-bit tail centroids sit at the edge of
#: their sample budget, stop on the Lloyd iteration cap rather than the
#: tolerance, and lose to the closed-form Gaussian baseline. A bundle that
#: carries the whole 2..8 ladder is captured at this multiple of the floor.
POOLED_TOKEN_HEADROOM: int = 3


def min_unique_token_floor() -> int:
    """Return the unique/pooled-real-token floor (``TKV_CALIB_MIN_UNIQUE_TOKENS``)."""
    return tkv_flags().calib_min_unique_tokens


def recommended_pooled_tokens() -> int:
    "Return the recommended pooled-token target for production calibration."
    return POOLED_TOKEN_HEADROOM * min_unique_token_floor()


def build_balanced_basket(
    *,
    tokenizer,
    target_tokens: int,
    num_prompts: int | None = None,
    device: str = "cuda",
    domains: Sequence[str] | None = None,
    corpus: dict[str, list[str]] | None = None,
    domain_counts: dict[str, int] | None = None,
    require_real: bool = True,
    min_unique_tokens: int | None = None,
    prompt_offset: int = 0,
) -> tuple[torch.Tensor, list[str]]:
    "Build a batch of prompt token IDs and domain labels."
    if require_real and corpus is None:
        floor = min_unique_token_floor() if min_unique_tokens is None else int(min_unique_tokens)
        return _build_real_basket(
            tokenizer=tokenizer,
            target_tokens=int(target_tokens),
            num_prompts=num_prompts,
            device=device,
            domains=domains,
            domain_counts=domain_counts,
            min_unique_tokens=floor,
            prompt_offset=int(prompt_offset),
        )

    # ── Embedded-CORPUS path (tests / OOD generalisation probes only).
    # Draws from the small in-repo fixtures and tiles. NOT for production
    # calibration — guarded behind ``require_real=False`` / an explicit
    # ``corpus=`` so it can never silently back a production bundle.
    pool_corpus = CORPUS if corpus is None else corpus

    if domain_counts is None and num_prompts is None:
        effective_counts = {d: c for d, c in DOMAIN_COUNTS.items() if d in pool_corpus}
    elif domain_counts is not None:
        effective_counts = dict(domain_counts)
    else:
        dom_list = list(domains) if domains is not None else list(pool_corpus.keys())
        effective_counts = {d: 0 for d in dom_list}
        for pi in range(int(num_prompts)):
            effective_counts[dom_list[pi % len(dom_list)]] += 1

    if domains is not None:
        keep = set(domains)
        effective_counts = {d: c for d, c in effective_counts.items() if d in keep}

    for d in effective_counts:
        if d not in pool_corpus:
            raise ValueError(f"unknown domain {d!r}. Known: {sorted(pool_corpus.keys())}")

    total = sum(effective_counts.values())
    if total < 1:
        raise ValueError(
            f"effective_counts has no prompts (counts={effective_counts}, "
            f"corpus keys={sorted(pool_corpus.keys())})"
        )

    rows: list[torch.Tensor] = []
    labels: list[str] = []
    for dom in sorted(effective_counts, key=lambda d: (-effective_counts[d], d)):
        for within_dom_idx in range(effective_counts[dom]):
            pool = pool_corpus[dom]
            rotated = pool[within_dom_idx % len(pool) :] + pool[: within_dom_idx % len(pool)]
            rows.append(_tile_to_length(rotated, target_tokens, tokenizer))
            labels.append(dom)
    return torch.stack(rows, dim=0).to(device), labels


def _tile_to_length(texts: list[str], target_tokens: int, tokenizer) -> torch.Tensor:
    """Tests/OOD only: tile small fixtures to ``target_tokens``."""
    out_ids: list[int] = []
    i = 0
    while len(out_ids) < target_tokens:
        chunk = tokenizer.encode(texts[i % len(texts)], add_special_tokens=(i == 0))
        out_ids.extend(chunk)
        i += 1
    return torch.tensor(out_ids[:target_tokens], dtype=torch.long)


def _build_real_basket(
    *,
    tokenizer,
    target_tokens: int,
    num_prompts: int | None,
    device: str,
    domains: Sequence[str] | None,
    domain_counts: dict[str, int] | None,
    min_unique_tokens: int,
    prompt_offset: int = 0,
) -> tuple[torch.Tensor, list[str]]:
    "Build a basket from distinct slices of the real corpus."
    from tkv.calibration.real_corpus import (
        DEFAULT_REAL_COUNTS,
        DOMAIN_ORDER,
        domain_token_stream,
    )

    real_domains = list(DOMAIN_ORDER)
    if domains is not None:
        keep = set(domains)
        # Map any caller-supplied domain names; only real-corpus domains apply
        # to the production path. If the caller passed embedded-CORPUS domain
        # names (en_code_python, ...) they are ignored here — production uses
        # the real domains. Honour an explicit real-domain subset.
        sel = [d for d in real_domains if d in keep]
        if sel:
            real_domains = sel

    # Row-count plan.
    if domain_counts is not None:
        counts = {d: int(c) for d, c in domain_counts.items() if d in real_domains}
        if not counts:
            counts = {d: 1 for d in real_domains}
    elif num_prompts is not None:
        counts = {d: 0 for d in real_domains}
        for pi in range(int(num_prompts)):
            counts[real_domains[pi % len(real_domains)]] += 1
        # A round-robin with num_prompts < len(real_domains) silently drops
        # whole domains from the basket (e.g. num_prompts=2 over 3 domains
        # drops one). A domain-incomplete objective basket is a measured cause
        # of the solver overfitting, so fail loud rather than drop silently.
        dropped = [d for d, c in counts.items() if c == 0]
        if dropped:
            raise ValueError(
                f"num_prompts={num_prompts} over {len(real_domains)} domains "
                f"{real_domains} leaves {dropped} with ZERO rows — the basket "
                f"is not domain-complete. Use num_prompts >= {len(real_domains)} "
                f"(ideally a multiple of it) so every domain is represented."
            )
    else:
        counts = {d: DEFAULT_REAL_COUNTS.get(d, 1) for d in real_domains}

    total_rows = sum(counts.values())
    if total_rows < 1:
        raise ValueError(f"real basket has no rows (counts={counts})")

    # Pre-tokenise each needed domain stream once; slice distinct windows.
    streams: dict[str, torch.Tensor] = {}
    for dom in counts:
        if counts[dom] > 0:
            streams[dom] = domain_token_stream(dom, tokenizer)

    rows: list[torch.Tensor] = []
    labels: list[str] = []
    seen_positions = 0
    # Deterministic layout: domains in DOMAIN_ORDER, rows in stream order.
    for dom in [d for d in DOMAIN_ORDER if d in counts and counts[d] > 0]:
        stream = streams[dom]
        n = stream.shape[0]
        # With a held-out offset the windows start after ``prompt_offset`` rows,
        # so the stream must hold offset+count rows of target_tokens each.
        need = (counts[dom] + prompt_offset) * target_tokens
        if n < target_tokens:
            raise ValueError(
                f"real-corpus domain {dom!r} has only {n} tokens < target_tokens"
                f"={target_tokens}; the materialised corpus is too small."
            )
        if n < need:
            raise ValueError(
                f"real-corpus domain {dom!r} has {n} tokens < {counts[dom]} distinct "
                f"non-overlapping rows of {target_tokens} at offset {prompt_offset} "
                f"(= {need}); reduce rows/offset or re-materialise a larger corpus. "
                f"NEVER tile to fill."
            )
        for r in range(counts[dom]):
            start = (r + prompt_offset) * target_tokens
            rows.append(stream[start : start + target_tokens].clone())
            labels.append(dom)
            seen_positions += target_tokens

    # Fail-loud uniqueness floor: the basket must hold >= MIN_UNIQUE_TOKENS
    # unique real token POSITIONS (distinct non-overlapping slices guarantee
    # uniqueness; this asserts we drew enough of them).
    if seen_positions < int(min_unique_tokens):
        raise ValueError(
            f"real basket has only {seen_positions} unique real token positions "
            f"< floor {min_unique_tokens}. Increase num_prompts/target_tokens. "
            f"REFUSING to tile/repeat to reach the floor (that produces a smoke "
            f"bundle)."
        )

    batch = torch.stack(rows, dim=0).to(device)
    return batch, labels


#: Minimum ``num_prompts`` for :func:`build_realkl_search_basket` -- domain
#: completeness only (every real domain gets >=1 row). NOT the recommended
#: size; see ``REALKL_SEARCH_DEFAULT_NUM_PROMPTS`` below.
REALKL_SEARCH_MIN_NUM_PROMPTS: int = len(("chat", "code", "retrieval"))

#: Default ``num_prompts`` for :func:`build_realkl_search_basket`: three rows
#: per real domain. The search compares two allocations by the SIGN of a
#: per-prompt KL difference, so the basket has to hold enough independent
#: prompts that the sample mean keeps that sign at the effect size the search
#: actually sees -- one row per domain is domain-complete but leaves the sign
#: decided by a single draw per domain. Raising it past the point where the
#: sign is stable only costs search time, which is the cheap direction.
#: ``test_default_basket_size_is_reliable_at_this_effect_size`` in
#: tests/test_realkl_search_basket.py holds the number against the real
#: per-prompt spread.
REALKL_SEARCH_DEFAULT_NUM_PROMPTS: int = 3 * REALKL_SEARCH_MIN_NUM_PROMPTS


def build_realkl_search_basket(
    *,
    tokenizer,
    target_tokens: int = 2048,
    num_prompts: int | None = None,
    domains: Sequence[str] | None = None,
) -> list[dict]:
    "Build a domain-complete prompt basket from the real corpus."
    from tkv.calibration.real_corpus import DOMAIN_ORDER, domain_token_stream

    real_domains = [d for d in DOMAIN_ORDER if domains is None or d in set(domains)]
    if not real_domains:
        raise ValueError(f"no known domains selected from {domains!r}; known: {DOMAIN_ORDER}")

    n = REALKL_SEARCH_DEFAULT_NUM_PROMPTS if num_prompts is None else int(num_prompts)
    if n < len(real_domains):
        raise ValueError(
            f"num_prompts={n} over {len(real_domains)} domains {real_domains} "
            f"leaves at least one domain with ZERO rows -- a domain-incomplete "
            f"real-KL search basket is a measured cause of the search ranking "
            f"a real allocation pair BACKWARDS (see this function's "
            f"docstring). Use num_prompts >= {len(real_domains)}, ideally "
            f">= {REALKL_SEARCH_DEFAULT_NUM_PROMPTS}."
        )

    counts = {d: 0 for d in real_domains}
    for pi in range(n):
        counts[real_domains[pi % len(real_domains)]] += 1

    prompts: list[dict] = []
    idx = 0
    for dom in [d for d in DOMAIN_ORDER if d in counts and counts[d] > 0]:
        stream = domain_token_stream(dom, tokenizer)
        available = stream.shape[0]
        need = counts[dom] * target_tokens
        if available < need:
            raise ValueError(
                f"real-corpus domain {dom!r} has {available} tokens < "
                f"{counts[dom]} distinct non-overlapping rows of "
                f"{target_tokens} (= {need}); reduce num_prompts/target_tokens "
                f"or re-materialise a larger corpus."
            )
        for r in range(counts[dom]):
            start = r * target_tokens
            ids = stream[start : start + target_tokens].tolist()
            prompts.append({"prompt_idx": idx, "prompt_token_ids": ids, "domain": dom})
            idx += 1
    return prompts
