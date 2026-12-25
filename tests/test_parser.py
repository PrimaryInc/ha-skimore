import importlib.util
import pathlib

ROOT = pathlib.Path(__file__).parent
spec = importlib.util.spec_from_file_location("parser_", ROOT.parent / "custom_components/skimore/parser.py")
p = importlib.util.module_from_spec(spec)
spec.loader.exec_module(p)


def page(name):
    return (ROOT / "fixtures" / name).read_text(encoding="utf8")


def test_oslo_status():
    d = p.parse_status(page("oslo.status.html"), "oslo")
    assert d["open"] is True and d["id"] == "29"
    assert d["lift_count"] == {"open": 6, "total": 8}
    assert d["slope_count"] == {"open": 13, "total": 21}
    assert d["lifts"][0] == {"name": "A Tryvann Ekspress", "open": True, "level": None}
    assert d["slopes"][0]["level"] == "green"
    assert len(d["maps"]) == 4 and len(d["cameras"]) == 14 and len(d["weather"]) == 7
    assert d["buy_url"] == "https://portal.skimore.no/#/resort?id=29"
    assert len(d["messages"]) == 4  # five on the page, one is a duplicate


def test_sno_status():
    d = p.parse_status(page("sno.status.html"), "sno")
    assert d["open"] is False
    assert len(d["slopes"]) == 4 and not any(s["open"] for s in d["slopes"])
    assert d["messages"]


def test_hours():
    days = p.parse_hours(page("oslo.tider.html"))
    assert len(days) == 7 and days[0]["times"] == [{"type": "", "time": "09.00–17.00"}]
    sno = p.parse_hours(page("sno.tider.html"))
    assert [t["type"] for t in sno[0]["times"]] == ["Alpint", "Langrenn"]


def test_prices():
    d = p.parse_prices(page("oslo.priser.html"))
    assert {"name": "Voksen", "info": "16–66 år", "price": "580,-"} in d["single"]
    assert d["tables"][0]["columns"][0] == "1 dag"


def test_strandafjellet():
    import datetime, json

    spec = importlib.util.spec_from_file_location("fnugg_", ROOT.parent / "custom_components/skimore/fnugg.py")
    fnugg = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(fnugg)
    d = fnugg.parse_resort(json.loads(page("strandafjellet.json")), datetime.date(2026, 12, 25))
    assert d["open"] is False and d["today"] == "Stengt"  # closed on Christmas Day
    assert d["calendar"][1]["times"][0]["time"] == "10.00–16.00"
    assert d["calendar"][6]["times"][0]["time"] == "10.00–15.00"  # New Year's Eve
    assert d["lift_count"] == {"open": 0, "total": 7} and d["slope_count"]["total"] == 19
    assert d["maps"] and {"name": "Dagskort", "info": "Voksen", "price": "645,-"} in d["prices"]["single"]


def test_holiday_hours_override_the_calendar():
    import datetime

    hours = p.parse_holiday(page("uvdal.jul.html"))
    assert hours["2026-12-25"] == "12.00–16.00"  # the calendar says 12–20
    assert hours["2026-12-24"] == "10.00–13.00" and hours["2026-12-29"] == "10.00–16.00"
    assert hours["2027-01-01"] == "12.00–16.00"
    data = {"open": True, "today": "12:00 - 20:00", "calendar": [{"day": "I dag", "date": "25. des", "times": [{"type": "", "time": "12.00–20.00"}]}]}
    late = p.apply_holiday(data, hours, datetime.datetime(2026, 12, 25, 16, 30))
    assert late["today"] == "12.00–16.00" and late["open"] is False and late["hours_note"]["calendar"] == "12:00 - 20:00"
    assert late["calendar"][0]["times"][0]["time"] == "12.00–16.00"
    assert p.apply_holiday(data, hours, datetime.datetime(2026, 12, 25, 13, 0))["open"] is True


def _notices():
    spec = importlib.util.spec_from_file_location("notices_", ROOT.parent / "custom_components/skimore/notices.py")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def test_notices_warn_only_when_hours_differ():
    import datetime

    n = _notices()
    today = datetime.date(2027, 2, 15)
    season = {(today + datetime.timedelta(days=i)).isoformat(): "10.00–17.00" for i in range(60)}
    check = lambda title, text: n.may_differ(title, text, datetime.date(2027, 2, 10), season, today)
    assert check("Vinterferie", "Vi holder åpent 10.00-20.00 i bakken 20. februar til 28. februar.")
    assert check("Privat arrangement", "Torsdag 19. februar stenger hele anlegget kl. 14.00.")
    assert check("Vær", "Heisene holder stengt 16. februar på grunn av vind.")
    assert not check("Vinterferie", "Vi holder åpent 10.00-17.00 i bakken hele ferien.")
    assert not check("Jul", "Anlegget er stengt 24. desember 2026.")  # over
    assert not check("Lavvoen", "Kjøkkenet har åpent 13.00-19.00.")
    assert not check("Pudder", "Nysnø i bakken, velkommen!")


def test_calendar_changes():
    import datetime

    n = _notices()
    old = {"2027-02-19": "09.00–17.00", "2027-02-20": "09.00–17.00"}
    new = {"2027-02-19": "09.00–17.00", "2027-02-20": "09.00–20.00", "2027-02-21": "09.00–17.00"}
    assert n.calendar_changes(old, new, datetime.date(2027, 2, 1)) == [("2027-02-20", "09.00–17.00", "09.00–20.00")]
    assert n.calendar_changes(old, new, datetime.date(2027, 3, 1)) == []
    assert n.calendar_changes({}, new, datetime.date(2027, 2, 1)) == []


def test_article_body_precedes_publication_line():
    page = "<article><header><h1>Romjul</h1></header><p>Vi har åpent 10-16.</p><p>Publisert 21. desember 2026 kl. 16.17</p><p>Flere nyheter Annet</p></article>"
    assert p.parse_article(page) == {"title": "Romjul", "published": "21. desember 2026", "text": "Vi har åpent 10-16."}


def test_dated_table_and_old_lists():
    table = "<article><p>Dato Åpningstid 19. – 23. desember 10:00 – 17:00 24. desember (Julaften) 10:00 – 14:00 1. – 3. januar 10:00 – 17:00</p><p>Publisert 14. desember 2026</p></article>"
    hours = p.parse_holiday(table)
    assert hours["2026-12-24"] == "10.00–14.00" and hours["2027-01-02"] == "10.00–17.00"
    old = "<article><p>Skiheis 28. mars: 10.00–16.00</p><p>Publisert 17. oktober 2026</p></article>"
    assert p.parse_holiday(old) == {}


def test_stale_and_side_notices_are_ignored():
    import datetime

    n = _notices()
    posted, today = datetime.date(2026, 10, 17), datetime.date(2026, 12, 25)
    assert not n.may_differ("Påsken", "Vi har åpent i bakken lørdag 28. mars 12.00-20.00.", posted, {}, today)
    assert not n.may_differ("Vinterferien", "Vinterferie uke 8. Vi holder åpent i bakken 12.00-21.00.", posted, {}, today)
    assert n.may_differ("Vinterferien", "Vinterferie uke 8. Vi holder åpent i bakken 12.00-21.00.", posted, {}, datetime.date(2027, 2, 15))
    assert not n.may_differ("Afterski i Lavvoen", "Transport til bakken, åpent 18.00-02.00.", today, {}, today)


def test_everyday_wording_in_resort_messages():
    import datetime

    n = _notices()
    today = datetime.date(2026, 12, 25)
    text = "Fra og med i dag holder vi åpent 09.00-17.00 tom 03.01.27 UNTATT den 24.12.26."
    args = ("Juleferie", text, datetime.date(2026, 12, 19))
    assert n.may_differ(*args, {"2027-01-03": "10.00–16.00"}, today)
    assert not n.may_differ(*args, {"2027-01-03": "09.00–17.00"}, today)


def test_rental_price_list_and_kind_words():
    page = """<div class="af-pr__et"><div class="af-pr__et-rad af-pr__et-rad--head"><span>Kjelkeutleie</span><span>Medlem</span><span>Ikke-medlem</span></div>
    <div class="af-pr__et-rad"><span class="af-pr__navn"><b>Voksen</b></span><span data-label="Medlem">Gratis</span><span data-label="Ikke-medlem">150,-</span></div></div>"""
    assert p.parse_prices(page)["tables"] == [
        {"name": "Kjelkeutleie", "columns": ["Medlem", "Ikke-medlem"], "rows": [{"name": "Voksen", "info": "", "prices": ["Gratis", "150,-"]}]}
    ]
    n = _notices()
    assert n.about_kind("HUT Moss stenger tidlig", "climbing")
    assert not n.about_kind("Vi holder åpent i bakken", "climbing")


def test_closed_resort_has_nothing_open():
    data = {"open": False, "lifts": [{"name": "A", "open": True}], "slopes": [{"name": "1", "open": False}],
            "lift_count": {"open": 1, "total": 1}, "slope_count": {"open": 0, "total": 1}}
    result = p.close_when_closed(data)
    assert result["lifts"] == [{"name": "A", "open": False}] and result["lift_count"] == {"open": 0, "total": 1}
    assert result["listed_open"] == {"lifts": 1, "slopes": 0}
    assert p.close_when_closed({**data, "open": True})["lift_count"]["open"] == 1
