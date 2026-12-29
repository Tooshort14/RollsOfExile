# Stats that no orb adds, only the Genesis Tree: the lists say so instead of showing nothing (a player looked for one on rings, 29 Dec 2026).
# Run: python tests/smoke_genesis.py
import json, os
HERE = os.path.dirname(os.path.abspath(__file__))
__file__ = os.path.join(HERE, "smoke_chaos.py")
exec(open(__file__).read().split("a=m.App()")[0])
AX = m.AX
a = m.App(); a.clog.enabled = False
ok = 0
def check(c, msg):
    global ok
    if not c:
        print("FAIL", msg); raise SystemExit(1)
    ok += 1
find = lambda cls, q: AX.genesis(a.affixes, a.extra, cls, q)
SPELLS = "#% increased Mana Cost Efficiency of Spells"

# ---- what is found
for q in ("mana cost", "Mana Cost Efficiency of Spells", "increased Mana Cost Efficiency of Spells", "EFFICIENCY spells", "24% increased Mana Cost Efficiency of Spells", "24(23-26)% increased Mana Cost Efficiency of Spells"):
    got = find("Rings", q); check([g[1] for g in got] == [SPELLS] and got[0][0] == "Prefix" and got[0][3] == "Genesis Tree", (q, got))
check(find("Amulets", "mana cost") and not find("Belts", "mana cost") and not find("Boots", "mana cost"), "rings and amulets have it, belts and boots never")
check(find("Rings", "") == [] and find("Rings", "xyz") == [] and len(find("Rings", "genesis")) > 9, "nothing without a search; all of them for 'genesis'")
check([g[3] for g in find("Rings", "remnants")] == ["Genesis Tree or Well of Souls"], ("this one has a second way", find("Rings", "remnants")))
check([g[3] for g in find("Amulets", "before life")] == ["Genesis Tree or Well of Souls"], find("Amulets", "before life"))
# ---- "only" has to be true: nothing that an orb can add, and nothing that corruption gives
cor = json.load(open(os.path.join(HERE, "..", "data", "PoE2_corruption.json"), encoding="utf-8")); seen = 0
for cls in ("Rings", "Amulets", "Belts"):
    orbs = {AX.template(a.extra.names[x[1]][1]) for b in a.pool.data[cls].values() for s in ("prefix", "suffix") for x in b.get(s, []) if x[1] in a.extra.names}
    vaal = {AX.template(cor["mods"][i]["text"]) for ids in cor["classes"][cls]["pools"].values() for i in ids if i in cor["mods"]}
    check(len(orbs) > 15 and len(vaal) > 5, (cls, len(orbs), len(vaal)))
    for _affix, label, top, _where in find(cls, "genesis"):
        seen += 1; t = AX.template(label); check(t not in orbs and t not in vaal, (cls, label)); check(top, label)
check(seen > 40, seen)

# ---- the list of stats: a line for each, that can't be picked
for mode in ("chaos", "ta", "guide"):
    p = m.StatPicker(a, mode); p._select_class("Rings"); n = iter(range(9999)); tags = {}
    def put(parent, where, values=(), tags=(), iid=None, T=tags):
        i = iid or f"i{next(n)}"; T[i] = (values, tags); return i
    p.tree.insert, p.tree.selection = put, lambda: ()
    p.search_var.set("mana cost"); tags.clear(); p._fill(); rows = [v[0][0] for v in tags.values()]
    check(any("NOT FROM ORBS" in r for r in rows) and any(SPELLS in r and "Genesis Tree only" in r for r in rows), (mode, rows))
    said = p.detail.config.call_args_list[-1][1]["text"]; check("orbs can't add it" in said, ("below the list, too, without a click: in a small window the line is cut off", said))
    iid = next(i for i, v in tags.items() if SPELLS in v[0][0]); check(iid not in p.rows and "23–26" in tags[iid][0][1], (mode, tags[iid])); check(not p.shown, "Add all shown leaves it out")
    p.tree.selection = lambda: (iid,); p._show_detail(); said = p.detail.config.call_args_list[-1][1]["text"]; check("orbs can't add it" in said and "Genesis Tree" in said, said); p.tree.selection = lambda: ()
    p.search_var.set("remnants"); tags.clear(); p._fill()
    if mode == "guide": check(p.rows and any("Well of Souls only" in v[0][0] for v in tags.values()) and not any("Genesis" in v[0][0] for v in tags.values()), "the planner can use that one")
    else: check(any("Genesis Tree or Well of Souls" in v[0][0] and "only" not in v[0][0] for v in tags.values()), [v[0][0] for v in tags.values()])
    p.search_var.set("xyzzy"); tags.clear(); p._fill(); check([v[0][0].strip() for v in tags.values()] == ["No stat matches that search."], tags)
    p.search_var.set(""); tags.clear(); p._fill(); check(len(p.rows) > 10 and not any("Genesis" in v[0][0] or "No stat" in v[0][0] for v in tags.values()), "without a search the list is as before")
    p.search_var.set("maximum mana"); tags.clear(); p._fill(); check(p.rows and not any("Genesis" in v[0][0] for v in tags.values()), "an ordinary stat"); check("Genesis" not in p.detail.config.call_args_list[-1][1]["text"], "and nothing about it below")

# ---- Search regex, the list for gear
a.rx_mode.set("Gear") if hasattr(a, "rx_mode") else None
a._rx_map_mode = lambda: None; a.vars["rx_gear_class"].set("Rings"); a.rx_q.set("mana cost"); rows = []
a.rx_tree.__class__.__getitem__ = lambda s, k: ("pick", "mod", "t2", "t1")
a.rx_tree.insert = lambda parent, where, iid=None, values=(), tags=(): rows.append((iid, values)); a._rx_fill()
check(any(SPELLS in str(v) and "Genesis Tree only" in str(v) and i.startswith("__") for i, v in rows) and not any("No stat matches" in str(v) for _i, v in rows), rows)
rows.clear(); a.rx_q.set("xyzzy"); a._rx_fill(); check(["No stat matches" in str(v) for _i, v in rows] == [True], rows)
print(f"{ok} checks passed")
