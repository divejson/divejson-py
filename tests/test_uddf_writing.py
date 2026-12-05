"""The decisions the writer makes, one at a time, on the smallest document that shows each.

`test_uddf_write_fixtures.py` runs whole logbooks through and checks that what comes back is
what went in; this file is about *why* the file in between looks the way it does. Almost
every case here is a place UDDF requires something DiveJSON does not, and the three answers
available are: write the format's own spelling for "not recorded", drop the value and say
so, or invent something. The third is never taken, and each test below says which of the
first two it is and what a reader will make of it.

The XSD is asserted throughout rather than in one place. It is the only check that can see
element *order*, and the order is a live hazard here — `informationbeforedive` and
`waypoint` are `xs:sequence`, so a member added to the writer in the wrong place produces a
file this repository's own reader is perfectly happy with and no other implementation can
open.
"""

from __future__ import annotations

import re
from decimal import Decimal
from typing import Any

import pytest
import xmlschema
from helpers import ROOT, for_the_xsd

from divejson import convert
from divejson.uddf_write import _EQUIPMENT_ELEMENT, compared, write_uddf
from divejson.validate import load_schema

STARTED_AT = "2026-04-17T11:49:23+02:00"

DIVE_UUID = "0198a6f0-9999-7001-8000-000000000001"
SITE_UUID = "0198a6f0-9999-7002-8000-000000000002"
TRIP_UUID = "0198a6f0-9999-7003-8000-000000000003"
GEAR_UUID = "0198a6f0-9999-7004-8000-000000000004"
CONTACT_UUID = "0198a6f0-9999-7020-8000-000000000020"
OTHER_CONTACT_UUID = "0198a6f0-9999-7021-8000-000000000021"


@pytest.fixture(scope="module")
def schema() -> xmlschema.XMLSchema:
    return xmlschema.XMLSchema(ROOT / "tests" / "fixtures" / "uddf_3.2.2.xsd")


def document(**members: Any) -> dict[str, Any]:
    """The smallest conforming document, plus whatever a test is about."""
    return {
        "format": "divejson",
        "version": "1.0",
        "exported_at": "2026-09-05T00:00:00+00:00",
        "generator": {"name": "tests"},
        **members,
    }


def one_dive(**members: Any) -> dict[str, Any]:
    """A document whose only dive carries `members`, `started_at` being REQUIRED.

    `profile` and `device` are lifted into the dive's one recording (§6.4a), which is where
    both now live: a test about a gas switch reads better as `one_dive(profile=…)` than as
    two levels of list literal, and a test that is *about* the recordings passes them whole.
    """
    profile, device = members.pop("profile", None), members.pop("device", None)
    if (profile or device) and "recordings" not in members:
        entry = {member: value for member, value in (("device", device), ("profile", profile)) if value}
        members["recordings"] = [entry]
    return document(dives=[{"uuid": DIVE_UUID, "started_at": STARTED_AT, **members}])


def recorded(document: dict[str, Any], index: int = 0) -> dict[str, Any]:
    """The first dive's `recordings[index]` of a document read back, or an empty dict."""
    recordings = document["dives"][0].get("recordings") or []
    return recordings[index] if index < len(recordings) else {}


def written(source: dict[str, Any], schema: xmlschema.XMLSchema | None = None) -> str:
    """The document as UDDF text, validated against the schema when one is passed."""
    data = write_uddf(source).data
    if schema is not None:
        schema.validate(for_the_xsd(data.decode("utf-8")))
    return data.decode("utf-8")


def read_back(source: dict[str, Any]) -> dict[str, Any]:
    return convert(write_uddf(source).data, format="uddf").document


def notes(source: dict[str, Any]) -> list[tuple[str, str, str]]:
    return [(note.kind, note.where, note.message) for note in write_uddf(source).notes]


def messages(source: dict[str, Any], where: str) -> list[str]:
    return [message for _, at, message in notes(source) if at == where]


# -- what a required element does when the document has nothing for it -----------------


def test_a_dive_with_no_depth_or_submerged_time_writes_the_zeros_the_format_forces(schema) -> None:
    """`<greatestdepth>` and `<diveduration>` are both mandatory, and DiveJSON's are not.

    Zero is not a fabricated reading here: it is the spelling UDDF leaves a writer with
    nothing to say, and this format's own reader takes it straight back off — `max_depth`
    and `submerged_time` both exclude zero in the schema, so a reader that read it as a
    measurement would be reading "the surface" out of "we do not know".
    """
    source = one_dive()
    text = written(source, schema)
    assert "<greatestdepth>0</greatestdepth>" in text
    assert "<diveduration>0</diveduration>" in text

    dive = read_back(source)["dives"][0]
    assert "max_depth" not in dive and "submerged_time" not in dive
    assert [kind for kind, where, _ in notes(source) if where == "dives/0"] == ["absent", "absent"]


def test_a_cylinder_with_no_start_pressure_keeps_everything_else(schema) -> None:
    """`<tankpressurebegin>` is mandatory, so the alternative is dropping the cylinder.

    The reference writer does drop it, having a `logbook.divejson` beside the export to keep
    it in. A converter has no such second file, and §6.3 names 0 as the absent-marker
    devices write — so the cylinder is written with one and arrives back with its size and
    its gas.
    """
    source = one_dive(cylinders=[{"volume": 12.0, "oxygen": 32.0, "end_pressure": 60.0}])
    assert "<tankpressurebegin>0</tankpressurebegin>" in written(source, schema)

    cylinder = read_back(source)["dives"][0]["cylinders"][0]
    assert cylinder == {"volume": 12.0, "oxygen": 32.0, "end_pressure": 60.0}
    assert [kind for kind, where, _ in notes(source) if where == "dives/0/cylinders/0"] == ["absent"]


def trip_of(*parts: Any) -> dict[str, Any]:
    """A document whose only trip is `parts`, which is every trip test's whole subject."""
    return document(trips=[{"uuid": TRIP_UUID, "name": "Weekend", "parts": list(parts)}])


@pytest.mark.parametrize(
    ("part", "written_date"),
    [
        ({"starts_on": "2026-05-01"}, "2026-05-01"),
        ({"ends_on": "2026-05-03"}, "2026-05-03"),
    ],
    ids=["start-only", "end-only"],
)
def test_a_part_with_one_date_writes_it_into_both_attributes(schema, part, written_date) -> None:
    """`<dateoftrip>`'s two attributes are both required, and §6.9a's dates are each optional.

    Symmetric because the format is: §6.9a makes each date independently optional, so an
    end with no start is as reachable as a start with no end, and the alternative to
    repeating the one date — dropping the element, which `minOccurs="0"` allows — would
    lose the date the document did carry.
    No fixture reaches either branch: the written corpus's three parts carry both dates,
    neither and both.
    """
    source = trip_of(part)
    assert f'startdate="{written_date}T00:00:00" enddate="{written_date}T00:00:00"' in written(source, schema)

    read = read_back(source)["trips"][0]["parts"][0]
    assert read == {"starts_on": written_date, "ends_on": written_date}
    assert [kind for kind, where, _ in notes(source) if where == "trips/0/parts/0"] == ["absent", "absent"]


def test_a_part_with_no_dates_gets_no_dateoftrip_at_all(schema) -> None:
    """The element is `minOccurs="0"`, so an undated part loses nothing and reports nothing."""
    source = trip_of({"location": {"name": "Sha'ab Ali"}})
    assert "<dateoftrip" not in written(source, schema)

    assert read_back(source)["trips"][0]["parts"] == [{"location": {"name": "Sha'ab Ali"}}]
    assert messages(source, "trips/0/parts/0") == []


def test_a_trip_with_no_parts_is_written_as_the_element_it_reads_back_from(schema) -> None:
    """`tripType` requires one `<trippart>`, and a partless trip has nothing to put in it.

    An empty `<name>` is a valid `xs:string` that the reader takes as no part at all, so
    the floor element round-trips to the partless trip it was written from — which is why
    nothing is reported for it.
    """
    source = document(trips=[{"uuid": TRIP_UUID, "name": "Weekend"}])
    text = written(source, schema)
    assert "<name />" in text and "<dateoftrip" not in text

    assert read_back(source)["trips"][0] == {"uuid": TRIP_UUID, "name": "Weekend"}
    assert messages(source, "trips/0/parts/0") == []


def test_a_placeless_part_says_what_a_reader_will_make_of_its_empty_name(schema) -> None:
    """`simpleNamedType` makes `<name>` mandatory, and the finding turns on the rest of the part.

    A dated placeless part comes back as itself, and so does one with a copy of where the
    diver stayed; one carrying none of a place, a date and a stay is the same element as the
    floor above, so it does not come back at all — and that is the one shape of part the self
    round trip loses.
    """
    dated = trip_of({"starts_on": "2026-05-01", "ends_on": "2026-05-03"})
    assert read_back(dated)["trips"][0]["parts"] == [{"starts_on": "2026-05-01", "ends_on": "2026-05-03"}]
    assert "reads back as the placeless part it is" in messages(dated, "trips/0/parts/0")[0]

    stayed = trip_of({"accommodation_uuid": CONTACT_UUID})
    stayed["contacts"] = [{"uuid": CONTACT_UUID, "name": "Grandma's house"}]
    written(stayed, schema)
    assert read_back(stayed)["trips"][0]["parts"] == [{"accommodation_uuid": CONTACT_UUID}]
    assert "reads back as the placeless part it is" in messages(stayed, "trips/0/parts/0")[0]

    empty = trip_of({})
    written(empty, schema)
    assert "parts" not in read_back(empty)["trips"][0]
    assert "reads back as no part at all" in messages(empty, "trips/0/parts/0")[0]


def test_parts_keep_the_divers_order_rather_than_date_order(schema) -> None:
    """§6.9a makes the array's order recorded data, and an undated part has no date order.

    Written in file order and read back in it, which is the whole of the mapping: UDDF's
    `<trippart>` sequence carries the order and neither side re-sorts.
    """
    source = trip_of(
        {"starts_on": "2026-05-08", "location": {"name": "Marsa Alam"}},
        {"location": {"name": "Hurghada"}},
        {"starts_on": "2026-05-01", "ends_on": "2026-05-03"},
    )
    divetrip = written(source, schema).partition("<divetrip>")[2]
    assert re.findall(r"<name>([^<]*)</name>", divetrip) == ["Weekend", "Marsa Alam", "Hurghada"]

    assert [part.get("location", {}).get("name") for part in read_back(source)["trips"][0]["parts"]] == [
        "Marsa Alam",
        "Hurghada",
        None,
    ]


# -- what is dropped rather than invented ----------------------------------------------


def test_a_site_with_coordinates_and_no_location_keeps_neither_a_name_nor_a_lie(schema) -> None:
    """`geographyType` makes `<location>` mandatory, and there is nothing honest to put in it.

    The reference writer repeats the site's own name there, which is defensible for an app
    exporting its own data and wrong here: a round trip would hand the diver back a
    `location` they never wrote, which is §5.4's fabrication with an extra step. So the
    position goes and the report says the position went.
    """
    source = document(
        sites=[{"uuid": SITE_UUID, "name": "The Chimney", "position": {"latitude": 1.5, "longitude": 2.5}}]
    )
    text = written(source, schema)
    assert "<geography>" not in text
    assert "<latitude>" not in text

    assert read_back(source)["sites"][0] == {"uuid": SITE_UUID, "name": "The Chimney"}
    assert "the position is dropped" in messages(source, "sites/0")[0]


def test_a_site_with_a_location_carries_its_coordinates(schema) -> None:
    """The other half of the rule: a place name is all `<geography>` was ever waiting for."""
    source = document(
        sites=[
            {
                "uuid": SITE_UUID,
                "name": "The Chimney",
                "location": {"name": "Milford Sound"},
                "position": {"latitude": -44.6301, "longitude": 167.8901},
            }
        ]
    )
    written(source, schema)
    assert read_back(source)["sites"][0]["position"] == {"latitude": -44.6301, "longitude": 167.8901}
    assert messages(source, "sites/0") == [] and messages(source, "sites/0/location") == []


def test_a_sites_locality_loses_everything_but_its_name_and_says_so(schema) -> None:
    """Two members with nowhere to go, each named at the locality's own path.

    A site's `<name>` is the site's own, so `<geography><location>` is the only slot the
    place has and `location.name` takes it. The rest of §6.9 has none: `<geography>`'s
    coordinates are the **site's** pin and not the locality's centre (§6.10), and UDDF has
    no box element anywhere.

    **Where each note sits is half the assertion.** The trip part's own call reports at the
    part's path, which is safe only because a part has no position of its own; mirrored onto
    a site, a dropped locality centre would say "no slot for position" beside the
    `<latitude>` this writer just wrote from the site's pin — the confusion §6.10 forbids in
    as many words.
    """
    source = document(
        sites=[
            {
                "uuid": SITE_UUID,
                "name": "Harrys Wall",
                "location": {
                    "name": "Milford Sound, New Zealand",
                    "position": {"latitude": -44.6414, "longitude": 167.8974},
                    "bbox": {"south": -44.7, "north": -44.58, "west": 167.8, "east": 167.99},
                },
                "position": {"latitude": -44.6301, "longitude": 167.8901},
            }
        ]
    )
    text = written(source, schema)
    assert "<location>Milford Sound, New Zealand</location>" in text
    assert "<latitude>-44.6301</latitude>" in text and "167.8974" not in text

    assert messages(source, "sites/0") == []
    assert sorted(messages(source, "sites/0/location")) == [
        "UDDF has no slot for bbox; it is not written",
        "UDDF has no slot for position; it is not written",
    ]

    site = read_back(source)["sites"][0]
    assert site["location"] == {"name": "Milford Sound, New Zealand"}
    assert site["position"] == {"latitude": -44.6301, "longitude": 167.8901}


def test_a_sites_other_names_altitude_and_depth_range_go_out_in_the_schemas_order(schema) -> None:
    """`<aliasname>` after the name, the altitude inside `<geography>`, and `<sitedata>`'s
    pair deep end first — `siteType` and `sitedataType` being sequences — and each comes
    back. The four members UDDF's site has no slot for are named and nothing else is."""
    source = document(
        sites=[
            {
                "uuid": SITE_UUID,
                "name": "Harrys Wall",
                "other_names": ["Harry's", "砂辺"],
                "location": {"name": "Milford Sound"},
                "position": {"latitude": -44.6301, "longitude": 167.8901},
                "external_ids": [{"registry": "openstreetmap", "identifier": "node/313862678"}],
                "depth_from": 4.5,
                "depth_to": 30,
                "water_type": "salt",
                "altitude": 12,
                "entry_types": ["boat", "shore"],
                "tags": ["wall"],
                "notes": "Black coral below 20 m.",
            }
        ]
    )
    text = written(source, schema)
    assert "<aliasname>Harry's</aliasname>" in text and "<altitude>12</altitude>" in text
    assert re.search(r"<maximumdepth>30</maximumdepth>\s*<minimumdepth>4.5</minimumdepth>", text)

    site = read_back(source)["sites"][0]
    assert (site["other_names"], site["altitude"], site["depth_from"], site["depth_to"]) == (
        ["Harry's", "砂辺"],
        12,
        4.5,
        30,
    )
    assert sorted(messages(source, "sites/0")) == [
        f"UDDF has no slot for {member}; it is not written"
        for member in ("entry_types", "external_ids", "tags", "water_type")
    ]


def test_one_end_of_a_depth_range_goes_out_alone(schema) -> None:
    source = document(sites=[{"uuid": SITE_UUID, "name": "The Chimney", "depth_from": 0}])
    text = written(source, schema)
    assert "<minimumdepth>0</minimumdepth>" in text and "<maximumdepth>" not in text
    assert read_back(source)["sites"][0]["depth_from"] == 0


def test_a_sites_altitude_goes_with_its_pin_where_it_has_no_locality(schema) -> None:
    """`<altitude>` lives in `<geography>`, which needs a place name the site does not have."""
    source = document(
        sites=[
            {
                "uuid": SITE_UUID,
                "name": "The Chimney",
                "position": {"latitude": 1.5, "longitude": 2.5},
                "altitude": 1800,
            }
        ]
    )
    assert "<geography>" not in written(source, schema)
    assert read_back(source)["sites"][0] == {"uuid": SITE_UUID, "name": "The Chimney"}
    assert "the position and the altitude are dropped" in messages(source, "sites/0")[0]

    alone = document(sites=[{"uuid": SITE_UUID, "name": "The Chimney", "altitude": 1800}])
    assert "the altitude is dropped" in messages(alone, "sites/0")[0]


def test_a_parts_place_goes_into_both_slots_and_keeps_its_coordinates(schema) -> None:
    """A part's `<geography><location>` is its place's name, so a position always has a place.

    The same name goes into the part's `<name>` too, which `simpleNamedType` requires and a
    reader takes only where the element is blank — so the pair reads back as one name and no
    finding. The box is the one member left with nowhere to go, and it is reported at the
    part's own path, the part having no pin of its own for the note to be mistaken about.
    """
    source = trip_of(
        {
            "location": {
                "name": "Chatham Rise crossing",
                "position": {"latitude": -43.9, "longitude": 179.9},
                "bbox": {"south": -44.2, "north": -43.6, "west": 179.5, "east": -179.6},
            }
        }
    )
    divetrip = written(source, schema).partition("<divetrip>")[2]
    assert "<name>Chatham Rise crossing</name>" in divetrip
    assert "<location>Chatham Rise crossing</location>" in divetrip
    assert "<latitude>-43.9</latitude>" in divetrip and "<longitude>179.9</longitude>" in divetrip

    assert messages(source, "trips/0/parts/0") == ["UDDF has no slot for bbox; it is not written"]
    assert read_back(source)["trips"][0]["parts"] == [
        {"location": {"name": "Chatham Rise crossing", "position": {"latitude": -43.9, "longitude": 179.9}}}
    ]


def test_a_dive_numbered_zero_is_not_written(schema) -> None:
    """`<divenumber>` is an `xs:positiveInteger`; §6.2 puts no floor under `number`.

    One element wrong would be a cheap price. A zero there makes the whole document
    invalid, which is a file nobody can open rather than a dive nobody can number.
    """
    source = one_dive(number=0)
    assert "<divenumber>" not in written(source, schema)
    assert "number" not in read_back(source)["dives"][0]
    assert "is a positive integer" in messages(source, "dives/0")[0]


def test_a_typed_event_with_no_label_is_dropped_rather_than_written_as_the_word(schema) -> None:
    """Writing `ppo2_high` as the marker's text would come back as a *label* saying that.

    §6.6's `label` holds the device's wording, and the type's own spelling is not wording any
    diver was shown — so the event goes rather than arriving with one the document never had.
    """
    source = one_dive(
        profile={
            "duration": 60_000,
            "depth": {"times": [0, 60_000], "values": [0, 500]},
            "events": [{"time": 30_000, "type": "ppo2_high"}],
        }
    )
    assert "<setmarker>" not in written(source, schema)
    assert "events" not in recorded(read_back(source))["profile"]
    assert "rather than written as the word" in messages(source, "dives/0/recordings/0/profile/events/0")[0]


def test_an_event_with_a_label_and_no_type_goes_out_and_comes_back_whole(schema) -> None:
    """§6.6's spelling of an unclassified event, which is what `<setmarker>` *is*."""
    source = one_dive(
        profile={
            "duration": 60_000,
            "depth": {"times": [0, 60_000], "values": [0, 500]},
            "events": [{"time": 30_000, "label": "Ceiling Broken"}],
        }
    )
    assert "<setmarker>Ceiling Broken</setmarker>" in written(source, schema)
    assert recorded(read_back(source))["profile"]["events"] == [{"time": 30_000, "label": "Ceiling Broken"}]
    assert messages(source, "dives/0/recordings/0/profile/events/0") == []


def test_a_typed_event_with_a_label_keeps_the_label_and_loses_the_type(schema) -> None:
    """The mirror of the labelled bookmark, and that way round on purpose.

    `<setmarker>ppo2_high</setmarker>` would return as an unclassified event labelled
    `ppo2_high`; `<setmarker>PO2 High</setmarker>` returns as the marker the diver saw. The
    alternative — dropping the event — loses the whole alarm class in the one direction this
    writer exists to make less lossy.
    """
    source = one_dive(
        profile={
            "duration": 60_000,
            "depth": {"times": [0, 60_000], "values": [0, 500]},
            "events": [{"time": 30_000, "type": "ppo2_high", "label": "PO2 High"}],
        }
    )
    assert "<setmarker>PO2 High</setmarker>" in written(source, schema)
    assert recorded(read_back(source))["profile"]["events"] == [{"time": 30_000, "label": "PO2 High"}]
    assert "the type is dropped" in messages(source, "dives/0/recordings/0/profile/events/0")[0]


def test_a_gas_switch_to_a_cylinder_this_dive_does_not_have_is_dropped(schema) -> None:
    """`<switchmix>`'s `ref` is an `xs:IDREF`, so there is nothing valid to point it at.

    Pointing it at some other dive's mix would say the diver breathed a gas they did not
    carry, which is worse than the switch going missing and saying so.
    """
    source = one_dive(
        cylinders=[{"start_pressure": 200.0, "oxygen": 21.0, "gas_number": 0}],
        profile={
            "duration": 60_000,
            "depth": {"times": [0, 60_000], "values": [0, 500]},
            "events": [{"time": 30_000, "type": "gas_switch", "gas_number": 7}],
        },
    )
    assert "<switchmix" not in written(source, schema)
    assert "the switch is dropped" in messages(source, "dives/0/recordings/0/profile/events/0")[0]


# -- gases, and why a cylinder does not share one inside a dive ------------------------


def test_two_cylinders_on_one_blend_get_a_mix_each(schema) -> None:
    """The sidemount pair, and the reason the mix key carries an occurrence.

    `<tankpressure ref>` addresses a *mix*, and the reader resolves a shared reference
    positionally: repeated references on one waypoint take the linking cylinders in order.
    A pair on one blend sharing a `<mix>` therefore comes back crossed the moment one of
    them misses a waypoint the other has — here the second cylinder's only reading is at
    600 s, where the first has none.
    """
    source = one_dive(
        cylinders=[
            {"start_pressure": 220.0, "oxygen": 18.0, "helium": 45.0, "gas_number": 0},
            {"start_pressure": 218.0, "oxygen": 18.0, "helium": 45.0, "gas_number": 1},
        ],
        profile={
            "duration": 600_000,
            "depth": {"times": [0, 600_000], "values": [0, 3000]},
            "pressures": [
                {"times": [0], "values": [2200], "gas_number": 0},
                {"times": [600_000], "values": [2000], "gas_number": 1},
            ],
        },
    )
    text = written(source, schema)
    assert text.count("<mix id=") == 2

    channels = recorded(read_back(source))["profile"]["pressures"]
    assert channels == [
        {"times": [0], "values": [2200], "gas_number": 0},
        {"times": [600_000], "values": [2000], "gas_number": 1},
    ]


def test_one_blend_across_two_dives_is_one_mix(schema) -> None:
    """Deduplication is across the logbook, so a hundred air dives do not define a hundred
    gases — it is only inside one dive that two cylinders are kept apart."""
    source = document(
        dives=[
            {
                "uuid": DIVE_UUID,
                "started_at": STARTED_AT,
                "cylinders": [{"start_pressure": 200.0, "oxygen": 21.0}],
            },
            {
                "uuid": "0198a6f0-9999-7005-8000-000000000005",
                "started_at": "2026-04-18T09:00:00+02:00",
                "cylinders": [{"start_pressure": 210.0, "oxygen": 21.0}],
            },
        ]
    )
    assert written(source, schema).count("<mix id=") == 1


def test_a_cylinder_whose_gas_nobody_recorded_still_gets_a_mix(schema) -> None:
    """"No mix was recorded" and "air" are different gases, and `<mix><name>` says which.

    The mix carries no `<o2>` at all, which is how UDDF says nothing about a gas — and it
    exists so that the cylinder's pressure channel has something to point at.
    """
    source = one_dive(
        cylinders=[{"start_pressure": 200.0, "gas_number": 0}],
        profile={
            "duration": 60_000,
            "depth": {"times": [0, 60_000], "values": [0, 500]},
            "pressures": [{"times": [0, 60_000], "values": [2000, 1500], "gas_number": 0}],
        },
    )
    text = written(source, schema)
    assert "<name>unrecorded</name>" in text
    assert "<o2>" not in text

    cylinder = read_back(source)["dives"][0]["cylinders"][0]
    assert cylinder == {"start_pressure": 200.0, "gas_number": 0}


def test_a_gas_number_that_is_a_label_comes_back_as_a_position() -> None:
    """§6.3 calls `gas_number` a label; UDDF records no numbering at all, so a reader
    recovers one by counting `<tankdata>` elements and the labels do not survive."""
    source = one_dive(
        cylinders=[
            {"start_pressure": 200.0, "oxygen": 21.0, "gas_number": 3},
            {"start_pressure": 190.0, "oxygen": 50.0, "gas_number": 5},
        ],
        profile={
            "duration": 60_000,
            "depth": {"times": [0, 60_000], "values": [0, 500]},
            "pressures": [{"times": [0], "values": [2000], "gas_number": 3}],
        },
    )
    assert [cylinder["gas_number"] for cylinder in read_back(source)["dives"][0]["cylinders"]] == [0, 1]
    assert any("records no cylinder numbering" in message for message in messages(source, "dives/0"))


def test_a_dive_whose_profile_needs_no_numbering_loses_its_gas_numbers_too() -> None:
    """The quieter half of the same rule, and the one a positional check alone would miss.

    A reader numbers cylinders **only** where the profile asks for it — a pressure channel,
    or a gas switch — so a dive with no profile at all comes back with no `gas_number`
    anywhere, however faithfully the document numbered them from 0.
    """
    source = one_dive(
        cylinders=[
            {"start_pressure": 200.0, "oxygen": 21.0, "gas_number": 0},
            {"start_pressure": 190.0, "oxygen": 50.0, "gas_number": 1},
        ]
    )
    assert all("gas_number" not in cylinder for cylinder in read_back(source)["dives"][0]["cylinders"])
    assert any("records no cylinder numbering" in message for message in messages(source, "dives/0"))


def test_a_numbering_that_survives_is_not_reported() -> None:
    """The one case the labels do come back: numbered from 0 by position, on a dive whose
    profile needs a numbering — which is what this converter's own reader produces."""
    source = one_dive(
        cylinders=[
            {"start_pressure": 200.0, "oxygen": 21.0, "gas_number": 0},
            {"start_pressure": 190.0, "oxygen": 50.0, "gas_number": 1},
        ],
        profile={
            "duration": 60_000,
            "depth": {"times": [0, 60_000], "values": [0, 500]},
            "pressures": [{"times": [0], "values": [2000], "gas_number": 1}],
        },
    )
    assert [cylinder["gas_number"] for cylinder in read_back(source)["dives"][0]["cylinders"]] == [0, 1]
    assert not any("records no cylinder numbering" in message for message in messages(source, "dives/0"))


# -- the mode and the decompression model ------------------------------------------------


def _with_readouts(**channels: Any) -> dict[str, Any]:
    """The smallest profile that carries a channel, on two depth samples."""
    return {"duration": 60_000, "depth": {"times": [0, 60_000], "values": [0, 500]}, **channels}


@pytest.mark.parametrize(
    ("mode", "spelling"),
    [
        ("open_circuit", "opencircuit"),
        ("closed_circuit", "closedcircuit"),
        ("semi_closed", "semiclosedcircuit"),
        ("freedive", "apnoe"),
    ],
)
def test_the_mode_is_written_on_the_first_waypoint_and_comes_back(schema, mode, spelling) -> None:
    """`apnoe` for a freedive because it is the older of UDDF's two spellings, and every
    3.2.x reader knows it — while the reader here reads both."""
    source = one_dive(recordings=[{"mode": mode, "profile": _with_readouts()}])
    text = written(source, schema)
    assert f'<divemode type="{spelling}" />' in text
    assert text.count("<divemode") == 1
    assert recorded(read_back(source))["mode"] == mode


def test_a_gauge_recording_has_no_uddf_spelling_and_is_reported(schema) -> None:
    """`divemodeType`'s five values do not include a computer run as a bottom timer, and
    writing the nearest is the guess §5.4 forbids."""
    source = one_dive(recordings=[{"mode": "gauge", "profile": _with_readouts()}])
    assert "<divemode" not in written(source, schema)
    assert "mode" not in recorded(read_back(source))
    assert "no value for a gauge recording" in messages(source, "dives/0/recordings/0/mode")[0]


def test_a_mode_with_no_samples_to_carry_it_is_reported(schema) -> None:
    """`<divemode>` is a `<waypoint>` child and nothing else, so a recording that kept no
    sample has nowhere to put one — and `mode` is inside the carried set, so without its own
    note the loss would be silent."""
    source = one_dive(recordings=[{"mode": "open_circuit", "device": {"model": "Perdix 3"}}])
    assert "<divemode" not in written(source, schema)
    assert "no samples to carry one" in messages(source, "dives/0/recordings/0/mode")[0]


def test_the_deco_model_is_dropped_because_uddf_wants_a_tissue_table(schema) -> None:
    """`<decomodel>` is an `xs:all` of `<buehlmann>`, `<rgbm>` and `<vpm>` with none of the
    three optional, and each requires a `<tissue>` carrying a half-time and its coefficients.

    §6.4c carries a family, a name and a gradient-factor pair and no tissue table, so there
    is no way to write one and stay valid against the schema these pairs are held to — and
    nothing is invented to satisfy a required element. The gradient factors reach the file
    nowhere at all: `<gradientfactorlow>` and `<gradientfactorhigh>` exist only inside
    `<buehlmann>`.
    """
    source = one_dive(
        recordings=[
            {
                "deco_model": {"algorithm": "buhlmann", "name": "ZHL-16C", "gf_low": 30, "gf_high": 70},
                "profile": _with_readouts(),
            }
        ]
    )
    text = written(source, schema)
    assert "<decomodel" not in text
    assert "gradientfactorlow" not in text
    assert "deco_model" not in recorded(read_back(source))
    assert "requires a tissue table" in messages(source, "dives/0/recordings/0/deco_model")[0]


# -- the profile -----------------------------------------------------------------------


def test_the_readout_channels_go_out_at_uddfs_scales_and_come_back_at_the_formats(schema) -> None:
    """The check `divejson conform` cannot make, and the one a wrong factor hides behind.

    The corpus compares a written file with a committed one and never reads it back, so a
    writer and a reader that disagreed about whether `<gradientfactor>` is percent or a
    fraction would produce two green corpora and a value a hundred times wrong. Every member
    this writer scales is here, at a value that cannot be confused with its own conversion.

    `0.67` rather than `67` for the gradient factor because this writer is **not** a
    generator `uddf-mapping.md`'s table names — it stamps `divejson convert` — so a file it
    produces is read back by the fraction branch of that rule.

    The heart rate is the one whose UDDF figure is no exact decimal: 83 beats a minute is
    1.3833… a second, and it comes back as 83 only because the reader rounds.
    """
    channels = {
        "heart_rate": {"times": [0], "values": [83]},
        "ndl": {"times": [0], "values": [5940]},
        "ppo2": {"times": [0], "values": [128]},
        "cns": {"times": [0], "values": [45]},
        "gradient_factor": {"times": [0], "values": [67]},
    }
    source = one_dive(profile=_with_readouts(**channels))
    text = written(source, schema)
    assert "<pulserate>1.383333333333333333333333333</pulserate>" in text
    assert "<nodecotime>5940</nodecotime>" in text
    assert "<calculatedpo2>1.28</calculatedpo2>" in text
    assert "<cns>4.5</cns>" in text
    assert "<gradientfactor>0.67</gradientfactor>" in text

    profile = recorded(read_back(source))["profile"]
    assert {name: profile[name] for name in channels} == channels


def test_the_two_channels_uddf_has_no_element_for_are_reported(schema) -> None:
    """There is no time-to-surface element in 3.2.1 and no surface gradient factor at all."""
    source = one_dive(
        profile=_with_readouts(
            tts={"times": [0], "values": [900]},
            surface_gradient_factor={"times": [0], "values": [141]},
        )
    )
    written(source, schema)
    reported = messages(source, "dives/0/recordings/0/profile")
    assert "UDDF has no slot for tts; it is not written" in reported
    assert "UDDF has no slot for surface_gradient_factor; it is not written" in reported


def test_a_reading_between_two_depth_samples_gets_its_own_waypoint(schema) -> None:
    """The union of the channels' times, not the depth channel's axis.

    The reference writer snaps everything onto depth and drops what cannot reach a
    waypoint, because Subsurface discards a depth-less waypoint and divelogs.de reads its
    missing depth as zero. Those are the right trades for a file written *for* those two
    and the wrong ones for a file written to be read back: a temperature at 30 s is a
    temperature at 30 s, and here it keeps its second and arrives with it.
    """
    source = one_dive(
        profile={
            "duration": 60_000,
            "depth": {"times": [0, 60_000], "values": [0, 500]},
            "temperature": {"times": [30_000], "values": [2450]},
        }
    )
    text = written(source, schema)
    assert text.count("<waypoint>") == 3

    profile = recorded(read_back(source))["profile"]
    assert profile["temperature"] == {"times": [30_000], "values": [2450]}
    assert profile["depth"] == {"times": [0, 60_000], "values": [0, 500]}


def test_a_millisecond_that_is_not_a_whole_second_goes_out_as_a_fraction(schema) -> None:
    """`<divetime>` is `xs:float` seconds and the axis milliseconds, so a time is divided by a
    thousand in decimal: a whole second is the integer it is, and `1200.02` comes back as
    exactly `1200020` — the self round trip is exact."""
    source = one_dive(
        profile={"duration": 1_200_020, "depth": {"times": [160, 60_000, 1_200_020], "values": [145, 500, 132]}}
    )
    text = written(source, schema)
    assert "<divetime>0.16</divetime>" in text
    assert "<divetime>60</divetime>" in text
    assert "<divetime>1200.02</divetime>" in text
    assert recorded(read_back(source))["profile"] == source["dives"][0]["recordings"][0]["profile"]


def test_a_heart_rate_outrunning_the_depths_sets_the_span_and_is_written(schema) -> None:
    """A wrist sensor keeps counting after the last depth, and the span a reader recomputes
    takes in the reading that outran it — so the duration that reading set is no loss."""
    source = one_dive(
        profile={
            "duration": 66_000,
            "depth": {"times": [0, 60_000], "values": [0, 500]},
            "heart_rate": {"times": [21_000, 66_000], "values": [57, 107]},
        }
    )
    text = written(source, schema)
    assert text.index("<divetime>66</divetime>") < text.index("<pulserate>1.783333333333333333333333333</pulserate>")
    assert messages(source, "dives/0/recordings/0/profile") == []
    assert recorded(read_back(source))["profile"] == source["dives"][0]["recordings"][0]["profile"]


def test_a_profile_duration_longer_than_its_samples_is_reported() -> None:
    """§6.4 defines the member as the span of the samples, and UDDF records no such member
    at all — so a reader recomputes it and a document claiming more comes back with less."""
    source = one_dive(profile={"duration": 900_000, "depth": {"times": [0, 60_000], "values": [0, 500]}})
    assert recorded(read_back(source))["profile"]["duration"] == 60_000
    assert "the profile's duration is 900 s where its samples span 60 s" in messages(
        source, "dives/0/recordings/0/profile"
    )[0]


def test_two_events_on_one_second_keep_the_first(schema) -> None:
    """`waypointType` carries one `<setmarker>`; the reference writer joins simultaneous
    markers with a separator, which comes back as one event labelled with two labels."""
    source = one_dive(
        profile={
            "duration": 60_000,
            "depth": {"times": [0, 60_000], "values": [0, 500]},
            "events": [
                {"time": 30_000, "label": "first"},
                {"time": 30_000, "label": "second"},
            ],
        }
    )
    written(source, schema)
    assert recorded(read_back(source))["profile"]["events"] == [{"time": 30_000, "label": "first"}]
    assert "the later event is dropped" in messages(source, "dives/0/recordings/0/profile/events/1")[0]


def test_a_marker_event_keeps_its_type_and_loses_its_label(schema) -> None:
    """The three named types are the only thing a round trip through `<setmarker>` has to
    go on, so a labelled safety stop keeps the half a reader can recognise."""
    source = one_dive(
        profile={
            "duration": 60_000,
            "depth": {"times": [0, 60_000], "values": [0, 500]},
            "events": [{"time": 30_000, "type": "safety_stop", "label": "at the line"}],
        }
    )
    assert "<setmarker>safety_stop</setmarker>" in written(source, schema)
    assert recorded(read_back(source))["profile"]["events"] == [{"time": 30_000, "type": "safety_stop"}]
    assert "the label is dropped" in messages(source, "dives/0/recordings/0/profile/events/0")[0]


# -- identity, gear and the diver ------------------------------------------------------


def test_ids_are_written_so_that_the_uuids_come_back(schema) -> None:
    """`xs:ID` is an `NCName` and cannot start with a digit, which a hex uuid regularly
    does — so the prefix is what lets `converting.md`'s identity rule read it back off."""
    source = document(
        diver={"uuid": "0198a6f0-9999-7000-8000-000000000000", "name": "Sam Reef"},
        dives=[{"uuid": DIVE_UUID, "started_at": STARTED_AT, "site_uuids": [SITE_UUID]}],
        sites=[{"uuid": SITE_UUID, "name": "The Chimney"}],
    )
    text = written(source, schema)
    assert f'id="dive-{DIVE_UUID}"' in text
    assert f'ref="site-{SITE_UUID}"' in text

    back = read_back(source)
    assert back["dives"][0]["uuid"] == DIVE_UUID
    assert back["dives"][0]["site_uuids"] == [SITE_UUID]
    assert back["diver"]["uuid"] == "0198a6f0-9999-7000-8000-000000000000"


def test_gear_is_written_in_the_schemas_order_and_not_the_documents(schema) -> None:
    """`equipmentType` is an `xs:sequence`, so a logbook's gear comes back grouped by type.

    Nothing is lost by it — every piece keeps its uuid — which is why it is not reported.
    """
    source = document(
        gear=[
            {"uuid": GEAR_UUID, "name": "Wrist computer", "type": "computer"},
            {"uuid": "0198a6f0-9999-7006-8000-000000000006", "name": "Fins", "type": "fins"},
            {"uuid": "0198a6f0-9999-7007-8000-000000000007", "name": "Boots", "type": "boots"},
        ]
    )
    text = written(source, schema)
    assert text.index("<boots") < text.index("<divecomputer") < text.index("<fins")
    assert [item["name"] for item in read_back(source)["gear"]] == ["Boots", "Wrist computer", "Fins"]


def test_gear_with_no_uddf_element_of_its_own_says_so(schema) -> None:
    """Every element in `equipmentType` is a type, so `<variouspieces>` is the honest one.

    The reference writer sends cutting tools to `<knife>` on the grounds that they are
    cutting tools; a converter does not, because `<knife>` asserts a knife where the
    catch-all asserts nothing and the report can then say what was lost. An element naming
    the broader kind is not a near one, which is why a wing is a `<buoyancycontroldevice>`
    while a backplate, which UDDF has no element for, is not.
    """
    source = document(
        gear=[
            {"uuid": GEAR_UUID, "name": "EMT shears", "type": "shears"},
            {"uuid": "0198a6f0-9999-7006-8000-000000000006", "name": "Steel backplate", "type": "backplate"},
        ]
    )
    text = written(source, schema)
    assert text.count("<variouspieces") == 2 and "<buoyancycontroldevice" not in text
    assert [item["type"] for item in read_back(source)["gear"]] == ["other", "other"]
    assert "does not name 'shears'" in messages(source, "gear/0")[0]
    assert messages(source, "gear/1") == [
        "UDDF's equipment vocabulary does not name 'backplate'; the piece is written as <variouspieces>, "
        "which reads back as 'other'"
    ]


def test_an_undergarment_tech_shorts_and_a_slate_are_various_pieces(schema) -> None:
    """UDDF has no element for any of the three. A `<suit>` of `<suittype>other` would read
    back as a wetsuit, a near type substituted for the true one, so the layer and the shorts
    go to the catch-all with the slate."""
    source = document(
        gear=[
            {"uuid": GEAR_UUID, "name": "Thinsulate undersuit", "type": "undergarment"},
            {"uuid": "0198a6f0-9999-7006-8000-000000000006", "name": "Pocket shorts", "type": "tech_shorts"},
            {"uuid": "0198a6f0-9999-7007-8000-000000000007", "name": "Wetnotes", "type": "slate"},
        ]
    )
    text = written(source, schema)
    assert text.count("<variouspieces") == 3 and "<suit" not in text
    assert [item["type"] for item in read_back(source)["gear"]] == ["other", "other", "other"]
    for where, gear_type in (("gear/0", "undergarment"), ("gear/1", "tech_shorts"), ("gear/2", "slate")):
        assert messages(source, where) == [
            f"UDDF's equipment vocabulary does not name '{gear_type}'; the piece is written as <variouspieces>, "
            "which reads back as 'other'"
        ]


def test_a_wing_is_written_as_the_buoyancy_control_device_it_is(schema) -> None:
    """UDDF's element for a BCD names the broader kind, so it says nothing false about a wing;
    the reader brings it back as the general `bcd`, and the report says the type did not
    survive, where a `bcd` written to the same element does."""
    source = document(
        gear=[
            {"uuid": "0198a6f0-9999-7005-8000-000000000005", "name": "Doubles wing", "type": "wing"},
            {"uuid": "0198a6f0-9999-7006-8000-000000000006", "name": "Jacket", "type": "bcd"},
            {"uuid": "0198a6f0-9999-7007-8000-000000000007", "name": "Boots", "type": "boots"},
            {"uuid": GEAR_UUID, "name": "Compass", "type": "compass"},
        ]
    )
    text = written(source, schema)
    assert text.count("<buoyancycontroldevice") == 2
    assert text.index("<boots") < text.index("<buoyancycontroldevice") < text.index("<compass")
    assert {item["name"]: item["type"] for item in read_back(source)["gear"]} == {
        "Doubles wing": "bcd",
        "Jacket": "bcd",
        "Boots": "boots",
        "Compass": "compass",
    }
    assert messages(source, "gear/0") == [
        "UDDF's equipment vocabulary does not name 'wing'; the piece is written as <buoyancycontroldevice>, "
        "which reads back as 'bcd'"
    ]
    assert messages(source, "gear/1") == []


def test_every_gear_type_has_a_row_of_its_own_in_the_writers_map() -> None:
    """The writer reads the map with the catch-all as its default, so a value the format gains
    with no row would be written as `<variouspieces>` with a note and fail nothing. This is
    the test that fails instead, and it fails on a row the format no longer has as well."""
    enum = load_schema()["$defs"]["gear_item"]["properties"]["type"]["enum"]
    assert set(_EQUIPMENT_ELEMENT) == set(enum)


def test_a_rebreather_and_a_scooter_are_written_as_themselves(schema) -> None:
    """Both have elements of their own, at their places in `equipmentType`'s sequence; a
    transmitter has none and goes to the catch-all, saying so."""
    source = document(
        gear=[
            {"uuid": "0198a6f0-9999-7005-8000-000000000005", "name": "Scooter", "type": "scooter"},
            {"uuid": "0198a6f0-9999-7006-8000-000000000006", "name": "Regulator", "type": "regulator"},
            {"uuid": "0198a6f0-9999-7007-8000-000000000007", "name": "CCR", "type": "rebreather"},
            {"uuid": "0198a6f0-9999-7008-8000-000000000008", "name": "Mask", "type": "mask"},
            {"uuid": GEAR_UUID, "name": "Pod", "type": "transmitter"},
        ]
    )
    text = written(source, schema)
    assert text.index("<mask") < text.index("<rebreather") < text.index("<regulator") < text.index("<scooter")
    assert {item["name"]: item["type"] for item in read_back(source)["gear"]} == {
        "Scooter": "scooter",
        "Regulator": "regulator",
        "CCR": "rebreather",
        "Mask": "mask",
        "Pod": "other",
    }
    assert messages(source, "gear/4") == [
        "UDDF's equipment vocabulary does not name 'transmitter'; the piece is written as <variouspieces>, "
        "which reads back as 'other'"
    ]


def test_a_cylinders_facts_are_written_on_its_tank(schema) -> None:
    """`tankType` extends `equipmentPieceType`, so its two children follow the notes, the
    suit's shape. A rated pressure and a lifetime figure have no element anywhere."""
    vessel = {
        "uuid": GEAR_UUID,
        "name": "Sidemount steel",
        "type": "cylinder",
        "notes": "Left",
        "volume": 12,
        "working_pressure": 232,
        "material": "steel",
        "dive_time": 3600,
    }
    source = document(gear=[vessel])
    text = written(source, schema)
    assert re.search(r"</notes>\s*<tankmaterial>steel</tankmaterial>\s*<tankvolume>0.012</tankvolume>\s*</tank>", text)
    assert read_back(source)["gear"][0] == {
        "uuid": GEAR_UUID,
        "name": "Sidemount steel",
        "type": "cylinder",
        "notes": "Left",
        "volume": 12.0,
        "material": "steel",
    }
    assert messages(source, "gear/0") == [
        "UDDF has no slot for dive_time; it is not written",
        "UDDF has no slot for working_pressure; it is not written",
    ]


def test_vessel_facts_on_a_piece_that_is_no_tank_are_reported(schema) -> None:
    """Only `<tank>` has the children, and the format allows the members on any type."""
    source = document(gear=[{"uuid": GEAR_UUID, "name": "Pony", "volume": 3, "material": "aluminium"}])
    assert "<tankvolume>" not in written(source, schema)
    assert messages(source, "gear/0")[:2] == [
        "UDDF has no slot for material; it is not written",
        "UDDF has no slot for volume; it is not written",
    ]


def _linked_dive(**cylinder: Any) -> dict[str, Any]:
    source = one_dive(cylinders=[{"oxygen": 32, "start_pressure": 200, "gear_uuid": GEAR_UUID, **cylinder}])
    source["gear"] = [{"uuid": GEAR_UUID, "name": "Sidemount steel", "type": "cylinder", "volume": 12}]
    return source


def test_a_linked_cylinder_links_its_tank_after_its_mix(schema) -> None:
    """The volume is stated on both elements: UDDF allows the `<tankdata>` figure as an
    override, and the readers this export serves take a size from `<tankdata>` alone."""
    source = _linked_dive(volume=12)
    text = written(source, schema)
    tankdata = re.search(r"<tankdata>.*?</tankdata>", text, re.S)
    assert tankdata is not None
    assert re.findall(r'<link ref="([^"]+)"', tankdata.group(0))[1] == f"gear-{GEAR_UUID}"
    assert "<tankvolume>0.012</tankvolume>" in tankdata.group(0)
    assert text.count("<tankvolume>0.012</tankvolume>") == 2
    assert read_back(source)["dives"][0]["cylinders"] == [
        {"volume": 12.0, "start_pressure": 200.0, "oxygen": 32.0, "gear_uuid": GEAR_UUID}
    ]
    assert [where for _, where, _ in notes(source) if where.startswith(("gear", "dives/0/cylinders"))] == []


def test_a_linked_cylinder_with_no_volume_comes_back_with_its_vessels(schema) -> None:
    """The one shape whose round trip gains a value: the `<tankdata>` states no size, and
    UDDF then makes the linked tank's the cylinder's."""
    source = _linked_dive()
    assert "<tankvolume>" not in re.search(r"<tankdata>.*?</tankdata>", written(source, schema), re.S).group(0)
    assert read_back(source)["dives"][0]["cylinders"][0]["volume"] == 12.0


def test_a_gear_finding_names_the_piece_it_is_about(schema) -> None:
    """The paths are the document's order and the elements are the schema's, and the two
    are different numbers — so a finding raised while writing a piece has to take its path
    from the piece rather than from wherever the pass that grouped them ended up.

    The boots are `gear/0` in the document and the *first* element written, `boots` opening
    `equipmentType`'s sequence and `variouspieces` closing it — so the SMB is where the
    grouping pass leaves its path, and only the boots carry the empty note.
    """
    source = document(
        gear=[
            {"uuid": GEAR_UUID, "name": "Rock boots", "type": "boots", "notes": ""},
            {"uuid": "0198a6f0-9999-7008-8000-000000000008", "name": "SMB", "type": "smb"},
        ]
    )
    written(source, schema)
    assert [where for _, where, message in notes(source) if "the note is empty" in message] == ["gear/0"]


def test_a_logbook_with_gear_and_no_diver_keeps_the_gear(schema) -> None:
    """`<equipment>` lives inside `<owner>`, so an absent diver would take the kit with it."""
    source = document(gear=[{"uuid": GEAR_UUID, "name": "Wrist computer", "type": "computer"}])
    text = written(source, schema)
    assert "<owner id=\"owner\">" in text

    back = read_back(source)
    assert "diver" not in back
    assert back["gear"][0]["uuid"] == GEAR_UUID


def test_a_one_token_name_leaves_the_surname_empty(schema) -> None:
    """`personalType` makes both names mandatory and DiveJSON holds one string. An empty
    `xs:string` is valid and says "we do not hold this", where repeating the given name
    would assert a surname the diver never gave."""
    source = document(diver={"name": "Cousteau"})
    text = written(source, schema)
    assert "<firstname>Cousteau</firstname>" in text
    assert "<lastname />" in text or "<lastname/>" in text
    assert read_back(source)["diver"]["name"] == "Cousteau"


DIVER_UUID = "0198a6f0-9999-7009-8000-000000000009"


def test_the_owners_children_go_in_the_schemas_order(schema) -> None:
    """`<owner>`'s type extends the one UDDF gives every person, so the sequence runs
    `personal`, `contact`, `equipment` and on to `diveinsurances` — and inside `<contact>`,
    `<phone>` before `<email>`. The reader takes children by name, so only the XSD sees it."""
    source = document(
        diver={
            "uuid": DIVER_UUID,
            "name": "Sam Reef",
            "email": "sam@example.org",
            "phone": "+44 7700 900123",
            "born_on": "1988-03-14",
            "insurances": [{"provider": "DAN Europe", "expires_on": "2027-03-31"}],
        },
        gear=[{"uuid": GEAR_UUID, "name": "Fins", "type": "fins"}],
    )
    text = written(source, schema)
    assert (
        text.index("<personal>")
        < text.index("<birthdate>")
        < text.index("<contact>")
        < text.index("<phone>")
        < text.index("<email>")
        < text.index("<equipment>")
        < text.index("<diveinsurances>")
    )
    assert read_back(source)["diver"] == source["diver"]
    assert notes(source) == []


def test_a_date_goes_out_widened_to_midnight_and_comes_back_a_date(schema) -> None:
    """`<birthdate>` and `<validdate>` hold an `xs:dateTime`, which a bare date fails."""
    source = document(
        diver={"born_on": "1988-03-14", "insurances": [{"provider": "DAN Europe", "expires_on": "2027-03-31"}]}
    )
    text = written(source, schema)
    assert re.search(r"<birthdate>\s*<datetime>1988-03-14T00:00:00</datetime>", text)
    assert re.search(r"<validdate>\s*<datetime>2027-03-31T00:00:00</datetime>", text)
    back = read_back(source)["diver"]
    assert back["born_on"] == "1988-03-14"
    assert back["insurances"] == [{"provider": "DAN Europe", "expires_on": "2027-03-31"}]


def test_an_owner_recorded_by_anything_this_maps_keeps_its_identity(schema) -> None:
    """The owner id follows the guard: a diver the document records by a phone alone is still
    that diver, and the id is what brings its uuid back."""
    source = document(diver={"uuid": DIVER_UUID, "phone": "+44 7700 900123"})
    assert f'<owner id="diver-{DIVER_UUID}">' in written(source, schema)
    assert read_back(source)["diver"] == source["diver"]


def test_an_insurances_number_has_no_element_and_is_reported(schema) -> None:
    source = document(diver={"name": "Sam Reef", "insurances": [{"provider": "DAN World", "number": "DW-88213"}]})
    assert "DW-88213" not in written(source, schema)
    assert messages(source, "diver/insurances/0") == ["UDDF has no slot for number; it is not written"]
    assert read_back(source)["diver"]["insurances"] == [{"provider": "DAN World"}]


def test_emergency_contacts_have_no_element_and_are_reported(schema) -> None:
    source = document(diver={"name": "Sam Reef", "emergency_contacts": [{"name": "Robin Reef"}]})
    assert "Robin" not in written(source, schema)
    assert messages(source, "diver") == ["UDDF has no slot for emergency_contacts; it is not written"]


def test_a_diver_recording_only_what_uddf_cannot_hold_writes_no_diver(schema) -> None:
    """Nothing in it maps, so an `<owner>` would be empty names that read back as nobody."""
    source = document(
        diver={"uuid": DIVER_UUID, "emergency_contacts": [{"name": "Robin Reef", "phone": "+44 7700 900456"}]},
        dives=[{"uuid": DIVE_UUID, "started_at": STARTED_AT}],
    )
    assert "<diver>" not in written(source, schema)
    assert messages(source, "diver") == [
        (
            "the document records nothing about the logbook's owner that UDDF's <owner> has an element for; "
            "no diver is written"
        )
    ]


PORTRAIT = {
    "uuid": "0198a6f0-9999-7010-8000-000000000010",
    "original_filename": "portrait.jpg",
    "content_type": "image/jpeg",
    "byte_size": 1024,
    "sha256": "0" * 64,
}


def test_a_portrait_beside_an_owner_is_reported_and_not_written(schema) -> None:
    """UDDF's `<owner>` has no image, and linking one from its notes gives it no role."""
    source = document(diver={"name": "Sam Reef", "portrait_file": PORTRAIT})
    assert "portrait.jpg" not in written(source, schema)
    assert messages(source, "diver") == ["UDDF has no slot for portrait_file; it is not written"]
    assert "portrait_file" not in read_back(source)["diver"]


def test_a_portrait_alone_writes_no_diver_and_the_guards_note_covers_it(schema) -> None:
    """The guard returns before `unmapped` runs, so its one note at `diver` is the report."""
    source = document(
        diver={"uuid": DIVER_UUID, "portrait_file": PORTRAIT},
        dives=[{"uuid": DIVE_UUID, "started_at": STARTED_AT}],
    )
    assert "<diver>" not in written(source, schema)
    assert messages(source, "diver") == [
        (
            "the document records nothing about the logbook's owner that UDDF's <owner> has an element for; "
            "no diver is written"
        )
    ]


# -- contacts -----------------------------------------------------------------------------


def contact(uuid: str = CONTACT_UUID, **members: Any) -> dict[str, Any]:
    return {"uuid": uuid, "name": "Blue Hole Divers", **members}


def test_a_contact_that_is_only_a_shop_goes_out_as_a_shop_and_says_its_role_back(schema) -> None:
    source = one_dive(contact_uuid=CONTACT_UUID)
    source["contacts"] = [contact(name="Reefside", roles=["shop"], phone="+20 100 555 0142")]
    text = written(source, schema)
    assert "<business>" in text
    assert f'<shop id="contact-{CONTACT_UUID}">' in text
    assert read_back(source)["contacts"] == source["contacts"]
    assert messages(source, "contacts/0") == []


def test_a_contacts_position_has_no_slot_and_is_reported(schema) -> None:
    """A base's and a shop's address carry no coordinates, and neither has a `<geography>`."""
    source = one_dive(contact_uuid=CONTACT_UUID)
    source["contacts"] = [
        contact(
            roles=["dive_center"],
            address={"city": "Dahab", "country": "Egypt"},
            position={"latitude": 28.5, "longitude": 34.5},
        )
    ]
    text = written(source, schema)
    assert "28.5" not in text
    assert "position" not in read_back(source)["contacts"][0]
    assert messages(source, "contacts/0") == ["UDDF has no slot for position; it is not written"]


def test_a_contacts_external_ids_have_no_slot_and_are_reported(schema) -> None:
    """Neither a `<divebase>` nor a `<shop>` holds a registry entry, as a `<site>` holds none."""
    source = one_dive(contact_uuid=CONTACT_UUID)
    source["contacts"] = [
        contact(
            roles=["dive_center"],
            external_ids=[{"registry": "openstreetmap", "identifier": "node/4433221100"}],
        )
    ]
    text = written(source, schema)
    assert "4433221100" not in text
    assert "external_ids" not in read_back(source)["contacts"][0]
    assert messages(source, "contacts/0") == ["UDDF has no slot for external_ids; it is not written"]


@pytest.mark.parametrize(
    ("roles", "said"),
    [
        (None, "the contact records none; the <divebase> it goes out as reads back as dive_center"),
        ([], "the contact records none; the <divebase> it goes out as reads back as dive_center"),
        (["school"], "say only dive_center back"),
        (["shop", "school"], "say only dive_center back"),
    ],
    ids=["absent", "empty", "school", "shop-and-school"],
)
def test_every_other_contact_is_a_divebase_and_roles_it_does_not_say_back_are_reported(schema, roles, said) -> None:
    source = one_dive(contact_uuid=CONTACT_UUID, site_uuids=[SITE_UUID])
    source["sites"] = [{"uuid": SITE_UUID, "name": "The Canyon"}]
    source["contacts"] = [contact(**({} if roles is None else {"roles": roles}))]
    text = written(source, schema)
    # `<divesite>` is a sequence of bases and then sites.
    assert text.index(f'<divebase id="contact-{CONTACT_UUID}">') < text.index("<site ")
    assert read_back(source)["contacts"][0]["roles"] == ["dive_center"]
    assert any(said in message for message in messages(source, "contacts/0"))


def test_a_dive_links_its_contact_after_its_sites(schema) -> None:
    """An importer reading one link takes the first as the dive's site, so the site leads."""
    source = one_dive(contact_uuid=CONTACT_UUID, site_uuids=[SITE_UUID])
    source["sites"] = [{"uuid": SITE_UUID, "name": "The Canyon"}]
    source["contacts"] = [contact(roles=["dive_center"])]
    text = written(source, schema)
    assert text.index(f'<link ref="site-{SITE_UUID}"') < text.index(f'<link ref="contact-{CONTACT_UUID}"')
    back = read_back(source)["dives"][0]
    assert (back["site_uuids"], back["contact_uuid"]) == ([SITE_UUID], CONTACT_UUID)


def test_a_parts_accommodation_is_a_numbered_copy_and_the_part_is_typed_by_the_contact(schema) -> None:
    """`accommodation-<n>` in document order, `boat` for a liveaboard and `hotel` otherwise."""
    source = trip_of(
        {"location": {"name": "Brothers"}, "accommodation_uuid": OTHER_CONTACT_UUID},
        {"location": {"name": "Dahab"}, "accommodation_uuid": CONTACT_UUID},
        {"location": {"name": "Dahab"}, "accommodation_uuid": CONTACT_UUID},
    )
    source["contacts"] = [
        contact(roles=["dive_center", "accommodation"], address={"city": "Dahab", "country": "Egypt"}),
        contact(OTHER_CONTACT_UUID, name="Northern Star", roles=["liveaboard"]),
    ]
    text = written(source, schema)
    assert re.findall(r'<trippart type="(\w+)"', text) == ["boat", "hotel", "hotel"]
    assert re.findall(r'<accomodation id="([\w-]+)"', text) == [f"accommodation-{n}" for n in range(3)]
    back = read_back(source)
    assert [part["accommodation_uuid"] for part in back["trips"][0]["parts"]] == [
        OTHER_CONTACT_UUID,
        CONTACT_UUID,
        CONTACT_UUID,
    ]
    by_uuid = {row["uuid"]: row for row in back["contacts"]}
    assert by_uuid[CONTACT_UUID] == source["contacts"][0]
    assert messages(source, "contacts/0") == []
    assert any("say only dive_center, accommodation back" in message for message in messages(source, "contacts/1"))


def test_a_part_whose_contact_shares_its_name_gets_no_copy(schema) -> None:
    """A reader folds a copy back by name alone, so a copy of either would come back as one."""
    source = trip_of({"location": {"name": "El Gouna"}, "accommodation_uuid": OTHER_CONTACT_UUID})
    source["contacts"] = [
        contact(name="Reefside", roles=["shop"], phone="+20 100 555 0142"),
        contact(OTHER_CONTACT_UUID, name=" reefside", roles=["accommodation"], notes="Guest house."),
    ]
    text = written(source, schema)
    assert "<accomodation" not in text and "type=" not in text
    back = read_back(source)
    assert back["trips"][0]["parts"] == [{"location": {"name": "El Gouna"}}]
    assert any("shares its name with another contact" in message for message in messages(source, "trips/0/parts/0"))
    # Its base carries a note, so it still comes back, as a base.
    assert {row["uuid"] for row in back["contacts"]} == {CONTACT_UUID, OTHER_CONTACT_UUID}


def test_a_name_only_contact_nothing_points_at_is_reported_as_the_placeholder_it_reads_as(schema) -> None:
    """The ordinary case is a school only a course or a card names, neither having a slot."""
    source = document(
        courses=[{"uuid": "0198a6f0-9999-7022-8000-000000000022", "name": "AOW", "contact_uuid": CONTACT_UUID}],
        contacts=[contact(roles=["school"])],
    )
    written(source, schema)
    assert "contacts" not in read_back(source)
    assert any("placeholder" in message for message in messages(source, "contacts/0"))


def test_a_name_only_contact_a_dive_links_is_not_a_placeholder(schema) -> None:
    source = one_dive(contact_uuid=CONTACT_UUID)
    source["contacts"] = [contact(roles=["dive_center"])]
    written(source, schema)
    assert read_back(source)["contacts"] == source["contacts"]
    assert messages(source, "contacts/0") == []


def test_what_a_contact_holds_beyond_its_slot_is_reported_from_the_record(schema) -> None:
    source = one_dive(contact_uuid=CONTACT_UUID)
    source["contacts"] = [
        contact(
            roles=["dive_center"],
            created_at="2026-03-02T18:00:00+02:00",
            address={"country": "Egypt", "extensions": {"com.example": {"plus_code": "8GX2+2F"}}},
            notes="",
            extensions={"com.example": {"rating": 4}},
        )
    ]
    written(source, schema)
    reported = [(where, message) for _, where, message in notes(source)]
    assert ("contacts/0", "UDDF has no slot for created_at; it is not written") in reported
    assert ("contacts/0", "UDDF has no slot for extensions; it is not written") in reported
    assert ("contacts/0/address", "UDDF has no slot for extensions; it is not written") in reported
    assert any(where == "contacts/0" and "the note is empty" in message for where, message in reported)


def test_a_contacts_phone_email_and_links_go_out_in_the_schemas_order(schema) -> None:
    """`contactType` is an `xs:sequence`: phone, then email, then one homepage per link."""
    source = one_dive(contact_uuid=CONTACT_UUID)
    source["contacts"] = [
        contact(
            roles=["dive_center"],
            phone="+20 69",
            email="desk@bluehole.example",
            links=[{"url": "https://bluehole.example/"}, {"url": "https://instagram.example/bh", "label": "Instagram"}],
        )
    ]
    text = written(source, schema)
    assert text.index("<phone>") < text.index("<email>") < text.index("<homepage>https://bluehole.example/")
    assert text.index("<homepage>https://bluehole.example/") < text.index("<homepage>https://instagram.example/bh")
    back = read_back(source)["contacts"]
    assert back[0]["links"] == [{"url": "https://bluehole.example/"}, {"url": "https://instagram.example/bh"}]
    assert {**back[0], "links": source["contacts"][0]["links"]} == source["contacts"][0]
    assert messages(source, "contacts/0/links/1") == ["UDDF has no slot for label; it is not written"]
    assert messages(source, "contacts/0/links/0") == []


def test_a_contact_with_links_alone_writes_its_contact_block(schema) -> None:
    source = one_dive(contact_uuid=CONTACT_UUID)
    source["contacts"] = [contact(roles=["dive_center"], links=[{"url": "https://bluehole.example/"}])]
    assert "<contact>" in written(source, schema)
    assert read_back(source)["contacts"] == source["contacts"]


def test_a_contact_reference_on_a_record_uddf_has_no_slot_for_goes_with_the_record(schema) -> None:
    source = document(
        certifications=[
            {
                "uuid": "0198a6f0-9999-7023-8000-000000000023",
                "agency": "padi",
                "name": "AOW",
                "contact_uuid": CONTACT_UUID,
            }
        ],
        contacts=[contact(roles=["school"], phone="+20 69")],
    )
    written(source, schema)
    assert ("dropped", "$", "UDDF has no slot for certifications; it is not written") in notes(source)
    assert read_back(source)["contacts"][0]["phone"] == "+20 69"


# -- people -------------------------------------------------------------------------------

PERSON_UUID = "0198a6f0-9999-7030-8000-000000000030"
OTHER_PERSON_UUID = "0198a6f0-9999-7031-8000-000000000031"


def person(uuid: str = PERSON_UUID, **members: Any) -> dict[str, Any]:
    return {"uuid": uuid, "name": "Ada Lovelace", **members}


def with_people(source: dict[str, Any], *people: dict[str, Any]) -> dict[str, Any]:
    source["people"] = list(people)
    return source


def test_a_person_is_a_buddy_after_the_owner_and_comes_back_whole(schema) -> None:
    """`diverType` is the owner and then the buddies; `personType` runs `personal`, `contact`
    and on to `notes`, and inside `<contact>` `<phone>` comes before `<email>`."""
    source = with_people(
        document(diver={"name": "Sam Reef"}),
        person(email="ada@example.org", phone="+44 20 7946 0000", notes="Night dives."),
    )
    text = written(source, schema)
    assert text.index("<owner") < text.index(f'<buddy id="person-{PERSON_UUID}">')
    assert re.search(r"<firstname>Ada</firstname>\s*<lastname>Lovelace</lastname>", text)
    assert text.index("<phone>") < text.index("<email>") < text.index("<notes>")
    assert read_back(source)["people"] == source["people"]
    assert notes(source) == []


@pytest.mark.parametrize(
    ("name", "first", "last"),
    [("Ada King Lovelace", "Ada", "King Lovelace"), ("Kim", "Kim", "")],
    ids=["split-at-the-first-space", "one-word"],
)
def test_a_name_splits_at_its_first_space_and_comes_back_byte_for_byte(schema, name, first, last) -> None:
    source = with_people(document(), person(name=name))
    text = written(source, schema)
    assert f"<firstname>{first}</firstname>" in text
    assert (f"<lastname>{last}</lastname>" if last else "<lastname />") in text
    assert read_back(source)["people"][0]["name"] == name
    assert messages(source, "people/0") == []


def test_other_whitespace_in_a_name_comes_back_as_single_spaces_and_says_so(schema) -> None:
    source = with_people(document(), person(name=" Ada  King\tLovelace "))
    written(source, schema)
    assert read_back(source)["people"][0]["name"] == "Ada King Lovelace"
    assert any("one space between its words" in message for message in messages(source, "people/0"))


def test_people_alone_write_an_owner_that_reads_back_as_no_diver(schema) -> None:
    """`<buddy>` cannot come before an `<owner>`, which is mandatory in `<diver>`."""
    source = with_people(document(), person())
    assert '<owner id="owner">' in written(source, schema)
    back = read_back(source)
    assert "diver" not in back and back["people"] == source["people"]


def test_a_persons_links_go_out_as_homepages_after_the_email_and_come_back_but_for_labels(schema) -> None:
    links = [{"url": "https://ada.example/", "label": "Site"}, {"url": "https://social.example/@ada"}]
    source = with_people(document(), person(email="ada@example.org", links=links))
    text = written(source, schema)
    assert text.index("<email>") < text.index("<homepage>https://ada.example/")
    assert text.index("<homepage>https://ada.example/") < text.index("<homepage>https://social.example/@ada")
    assert read_back(source)["people"][0]["links"] == [{"url": link["url"]} for link in links]
    assert messages(source, "people/0/links/0") == ["UDDF has no slot for label; it is not written"]
    assert messages(source, "people/0") == []


def test_links_on_records_uddf_has_no_slot_for_are_reported_with_the_record(schema) -> None:
    """A gear item's `<manufacturer>` takes a contact block, but a manual's address there would
    say the maker's homepage is that page; a trip has no contact block at all."""
    links = [{"url": "https://maker.example/manual.pdf", "label": "Manual"}]
    source = document(
        gear=[{"uuid": "0198a6f0-9999-7040-8000-000000000040", "name": "Fins", "type": "fins", "links": links}],
        trips=[{"uuid": TRIP_UUID, "name": "Weekend", "links": links}],
    )
    text = written(source, schema)
    assert "<homepage>" not in text
    assert messages(source, "gear/0") == ["UDDF has no slot for links; it is not written"]
    assert messages(source, "trips/0") == ["UDDF has no slot for links; it is not written"]


def test_what_a_person_holds_beyond_its_slot_is_reported_from_the_record(schema) -> None:
    source = with_people(
        document(),
        person(created_at="2026-03-02T18:00:00+02:00", notes="", extensions={"com.example": {"linked": True}}),
    )
    written(source, schema)
    assert messages(source, "people/0") == [
        "UDDF has no slot for created_at; it is not written",
        "UDDF has no slot for extensions; it is not written",
        "the note is empty, and an empty <para> reads back as no note at all; nothing is written for it",
    ]


def test_a_dive_links_its_people_after_its_sites_and_its_contact(schema) -> None:
    """In the dive's own order, and a `buddy` reference is the plain link that loses nothing."""
    source = one_dive(
        site_uuids=[SITE_UUID],
        contact_uuid=CONTACT_UUID,
        people=[{"person_uuid": OTHER_PERSON_UUID, "role": "buddy"}, {"person_uuid": PERSON_UUID, "role": "buddy"}],
    )
    source["sites"] = [{"uuid": SITE_UUID, "name": "The Canyon"}]
    source["contacts"] = [contact(roles=["dive_center"])]
    with_people(source, person(), person(OTHER_PERSON_UUID, name="Kim"))
    text = written(source, schema)
    assert (
        text.index(f'<link ref="site-{SITE_UUID}"')
        < text.index(f'<link ref="contact-{CONTACT_UUID}"')
        < text.index(f'<link ref="person-{OTHER_PERSON_UUID}"')
        < text.index(f'<link ref="person-{PERSON_UUID}"')
    )
    assert read_back(source)["dives"][0]["people"] == source["dives"][0]["people"]
    assert [where for _, where, _ in notes(source) if "people" in where] == []


def test_a_guide_goes_out_under_the_base_the_dive_links_and_comes_back_a_guide(schema) -> None:
    """One `<guide>` per base and person, between the base's `<contact>` and its `<notes>`,
    which is where `divebaseType`'s sequence puts it — and the dives link the guide."""
    guide = {"person_uuid": PERSON_UUID, "role": "guide"}
    source = document(
        dives=[
            {"uuid": DIVE_UUID, "started_at": STARTED_AT, "contact_uuid": CONTACT_UUID, "people": [guide]},
            {
                "uuid": "0198a6f0-9999-7011-8000-000000000011",
                "started_at": STARTED_AT,
                "contact_uuid": CONTACT_UUID,
                "people": [{"person_uuid": OTHER_PERSON_UUID, "role": "buddy"}, guide],
            },
        ],
        contacts=[contact(roles=["dive_center"], phone="+20 69", notes="Jeeps.")],
        people=[person(), person(OTHER_PERSON_UUID, name="Kim")],
    )
    text = written(source, schema)
    assert re.findall(r'<guide id="([\w-]+)">', text) == ["guide-0"]
    assert text.index("<phone>+20 69") < text.index('<guide id="guide-0">') < text.index("<para>Jeeps.")
    assert text.count('<link ref="guide-0" />') == 2
    back = read_back(source)
    assert [dive["people"] for dive in back["dives"]] == [dive["people"] for dive in source["dives"]]
    assert back["contacts"] == source["contacts"]
    # The dives' depths and durations, and nothing about the people.
    assert {where for _, where, _ in notes(source)} == {"dives/0", "dives/1"}


@pytest.mark.parametrize(
    "contacts",
    [[], [contact(roles=["shop"])]],
    ids=["no-contact", "a-shop"],
)
def test_a_guide_with_no_base_to_hold_it_is_a_plain_link_and_says_so(schema, contacts) -> None:
    """A `<shop>` has no `<guide>` in UDDF, and a dive with no contact has nothing to put one in."""
    source = one_dive(people=[{"person_uuid": PERSON_UUID, "role": "guide"}])
    if contacts:
        source["dives"][0]["contact_uuid"] = CONTACT_UUID
        source["contacts"] = contacts
    with_people(source, person())
    text = written(source, schema)
    assert "<guide " not in text and f'<link ref="person-{PERSON_UUID}"' in text
    assert read_back(source)["dives"][0]["people"] == [{"person_uuid": PERSON_UUID, "role": "buddy"}]
    assert any("this dive links none" in message for message in messages(source, "dives/0/people/0"))


@pytest.mark.parametrize("role", ["instructor", "student", "companion"])
def test_a_role_uddf_cannot_spell_on_a_dive_is_a_plain_link_and_says_so(schema, role) -> None:
    source = with_people(one_dive(people=[{"person_uuid": PERSON_UUID, "role": role}]), person())
    written(source, schema)
    assert read_back(source)["dives"][0]["people"] == [{"person_uuid": PERSON_UUID, "role": "buddy"}]
    assert messages(source, "dives/0/people/0") == [
        f"UDDF has no spelling for the role {role} on a dive; the reference goes out as a plain link and comes "
        "back as buddy"
    ]


def test_a_reference_with_no_role_comes_back_a_buddy_and_says_so(schema) -> None:
    """A plain link reads as a buddy, so "was there" cannot survive it — and a companion who
    stayed on the boat did not dive alongside anyone."""
    source = with_people(one_dive(people=[{"person_uuid": PERSON_UUID}]), person())
    written(source, schema)
    assert read_back(source)["dives"][0]["people"] == [{"person_uuid": PERSON_UUID, "role": "buddy"}]
    assert [(kind, where) for kind, where, _ in notes(source) if "people" in where] == [
        ("dropped", "dives/0/people/0")
    ]


def test_a_role_this_version_does_not_define_is_read_as_none() -> None:
    """§5.6, for a document from a later minor whose vocabulary has grown: the reference is kept
    and goes out as one with no role would."""
    source = with_people(one_dive(people=[{"person_uuid": PERSON_UUID, "role": "assistant"}]), person())
    assert f'<link ref="person-{PERSON_UUID}" />' in written(source)
    assert messages(source, "dives/0/people/0") == [
        "the reference records no role, and the plain link it goes out as reads back as buddy"
    ]


def test_a_references_extensions_have_no_slot_and_are_reported(schema) -> None:
    reference = {"person_uuid": PERSON_UUID, "role": "buddy", "extensions": {"com.example": {"signed": True}}}
    source = with_people(one_dive(people=[reference]), person())
    written(source, schema)
    assert messages(source, "dives/0/people/0") == ["UDDF has no slot for extensions; it is not written"]


def test_a_trips_and_a_courses_people_have_no_slot_and_go_with_them(schema) -> None:
    """`<trippart>` links only a dive base, and UDDF has no course."""
    source = with_people(
        document(
            trips=[{"uuid": TRIP_UUID, "name": "Spring", "people": [{"person_uuid": PERSON_UUID, "role": "companion"}]}],
            courses=[
                {
                    "uuid": "0198a6f0-9999-7022-8000-000000000022",
                    "name": "AOW",
                    "people": [{"person_uuid": PERSON_UUID, "role": "instructor"}],
                }
            ],
        ),
        person(),
    )
    written(source, schema)
    assert messages(source, "trips/0") == ["UDDF has no slot for people; it is not written"]
    assert ("dropped", "$", "UDDF has no slot for courses; it is not written") in notes(source)
    back = read_back(source)
    assert "people" not in back["trips"][0] and back["people"] == source["people"]


# -- sightings ------------------------------------------------------------------------------

SPECIES_UUID = "0198a6f0-9999-7040-8000-000000000040"


def test_sightings_have_a_slot_and_are_not_written_into_it(schema) -> None:
    """`<observations>` is where a dive's sightings would go, so the report cannot say there
    is no slot, as it says of every member it has nowhere to put. What stops the writer is the
    class a `<species>` sits under, which §6.11 does not carry, and the class-free spelling,
    which keeps neither the count nor the note."""
    source = one_dive(sightings=[{"species_uuid": SPECIES_UUID, "count": 3, "notes": "Under the wreck"}])
    source["species"] = [{"uuid": SPECIES_UUID, "scientific_name": "Pterois volitans"}]
    text = written(source, schema)
    assert "<observations" not in text and "Pterois" not in text
    for where, member in (("dives/0/sightings", "sightings"), ("$", "species")):
        (message,) = [message for message in messages(source, where) if "species" in message]
        assert "under a class" in message and message.endswith(f"the {member} are not written")
        assert "no slot" not in message
    back = read_back(source)
    assert "sightings" not in back["dives"][0] and "species" not in back


# -- the type, the rating and the conditions ----------------------------------------------


def _vocabulary(member: str) -> list[str]:
    """A dive member's values, through the definition a dive and a site share where it has one."""
    defined = load_schema()["$defs"]
    definition = defined["dive"]["properties"][member]
    if "$ref" in definition:
        definition = defined[definition["$ref"].rsplit("/", 1)[-1]]
    return definition["enum"]


def test_the_members_with_a_slot_go_where_the_xsd_puts_them_and_come_back(schema) -> None:
    """`<airtemperature>` between `<datetime>` and `<altitude>`, `<apparatus>` and `<platform>`
    between `<equipmentused>` and `<tripmembership>`: `informationbeforedive` is a sequence, so
    the XSD pass is what holds each position."""
    members = {
        "type": "open_circuit",
        "rating": 4,
        "altitude": 120,
        "air_temperature": 24.3,
        "current": "strong",
        "entry_type": "shore",
        "weight": 4.0,
    }
    source = one_dive(**members)
    source["trips"] = [{"uuid": TRIP_UUID, "name": "Weekend"}]
    source["dives"][0]["trip_uuid"] = TRIP_UUID
    text = written(source, schema)
    order = ["<datetime>", "<airtemperature>297.45<", "<altitude>", "<equipmentused>", "<apparatus>open-scuba<", "<platform>beach-shore<", "<tripmembership"]
    assert [text.index(tag) for tag in order] == sorted(text.index(tag) for tag in order)
    assert "<current>hard-current</current>" in text
    assert re.search(r"<rating>\s*<ratingvalue>8</ratingvalue>\s*</rating>", text)
    back = read_back(source)["dives"][0]
    assert {member: back.get(member) for member in members} == members
    assert notes(source) == [
        ("absent", "dives/0", "the dive records no maximum depth, and UDDF's <greatestdepth> is mandatory; 0 is written, which readers of this format take as not recorded"),
        ("absent", "dives/0", "the dive records no submerged time, and UDDF's <diveduration> is mandatory; 0 is written, which readers of this format take as not recorded"),
    ]


@pytest.mark.parametrize("celsius", [24.3, 0, -1.7, 31.05])
def test_the_air_temperature_goes_out_in_kelvin_and_comes_back_exactly(celsius: float, schema) -> None:
    source = one_dive(air_temperature=celsius)
    kelvin = Decimal(str(celsius)) + Decimal("273.15")
    assert f"<airtemperature>{format(kelvin.normalize(), 'f')}</airtemperature>" in written(source, schema)
    assert read_back(source)["dives"][0]["air_temperature"] == celsius


@pytest.mark.parametrize(
    ("hundredths", "kelvin"),
    [
        (2711, "300.26"),  # 27.11 + 273.15
        (2360, "296.75"),  # a D5's 23.6 C, its tenths written at the channel's grain
        (0, "273.15"),
        (-150, "271.65"),
    ],
)
def test_a_temperature_sample_goes_out_in_kelvin_and_comes_back_exactly(hundredths: int, kelvin: str, schema) -> None:
    source = one_dive(
        profile={
            "duration": 60_000,
            "depth": {"times": [0, 60_000], "values": [0, 500]},
            "temperature": {"times": [0], "values": [hundredths]},
        }
    )
    assert f"<temperature>{kelvin}</temperature>" in written(source, schema)
    assert recorded(read_back(source))["profile"]["temperature"] == {"times": [0], "values": [hundredths]}


@pytest.mark.parametrize("rating", range(1, 6))
def test_a_rating_goes_out_doubled_and_comes_back_whole(rating: int, schema) -> None:
    """Even steps only, so the reader's halving never rounds."""
    source = one_dive(rating=rating)
    assert f"<ratingvalue>{2 * rating}</ratingvalue>" in written(source, schema)
    assert read_back(source)["dives"][0]["rating"] == rating


@pytest.mark.parametrize(
    ("member", "value", "tag", "text"),
    [
        ("type", "open_circuit", "apparatus", "open-scuba"),
        ("type", "closed_circuit", "apparatus", "rebreather"),
        ("type", "semi_closed", "apparatus", "rebreather"),
        ("type", "surface_supplied", "apparatus", "surface-supplied"),
        ("type", "freedive", "apparatus", None),
        ("type", "snorkel", "apparatus", None),
        ("entry_type", "shore", "platform", "beach-shore"),
        ("entry_type", "pier", "platform", "pier"),
        # UDDF's boats are each a kind of boat, and a plain one would be written as one of them.
        ("entry_type", "boat", "platform", None),
        ("entry_type", "pool", "platform", None),
        ("current", "none", "current", "no-current"),
        ("current", "light", "current", "mild-current"),
        ("current", "moderate", "current", "moderate-current"),
        ("current", "strong", "current", "hard-current"),
        ("current", "extreme", "current", "very-hard-current"),
    ],
)
def test_each_value_goes_out_as_its_uddf_element_or_not_at_all(
    member: str, value: str, tag: str, text: str | None, schema
) -> None:
    file = written(one_dive(**{member: value}), schema)
    if text is None:
        assert f"<{tag}>" not in file
    else:
        assert f"<{tag}>{text}</{tag}>" in file


@pytest.mark.parametrize(
    ("member", "value"),
    [(member, value) for member in ("type", "entry_type", "current") for value in _vocabulary(member)],
)
def test_every_value_comes_back_or_is_reported(member: str, value: str, schema) -> None:
    """Read off the schema, so a value a later minor adds is held to this without a row here."""
    source = one_dive(**{member: value})
    written(source, schema)
    came_back = read_back(source)["dives"][0].get(member)
    reported = [(kind, message) for kind, where, message in notes(source) if where == f"dives/0/{member}"]
    if came_back == value:
        assert reported == []
    else:
        assert [kind for kind, _ in reported] == ["dropped"]


def test_semi_closed_goes_out_as_the_rebreather_and_says_what_comes_back(schema) -> None:
    source = one_dive(type="semi_closed")
    written(source, schema)
    assert read_back(source)["dives"][0]["type"] == "closed_circuit"
    assert messages(source, "dives/0/type") == [
        "UDDF's <apparatus> does not name 'semi_closed'; it is written as 'rebreather', which reads back as 'closed_circuit'"
    ]


def test_the_tags_the_waves_the_weather_and_the_boat_have_no_slot(schema) -> None:
    source = one_dive(tags=["night", "wreck"], waves="slight", weather="overcast", boat_name="Legend")
    text = written(source, schema)
    assert "night" not in text and "Legend" not in text
    assert messages(source, "dives/0") == [
        f"UDDF has no slot for {member}; it is not written" for member in ("boat_name", "tags", "waves", "weather")
    ] + [
        "the dive records no maximum depth, and UDDF's <greatestdepth> is mandatory; 0 is written, which readers of this format take as not recorded",
        "the dive records no submerged time, and UDDF's <diveduration> is mandatory; 0 is written, which readers of this format take as not recorded",
    ]


# -- the file itself -------------------------------------------------------------------


def test_the_comparison_ignores_the_generator_and_nothing_else() -> None:
    """What a writer pair is compared on: two runs of one writer differ in the version they
    stamp and in nothing else, and a corpus that failed on a release is one nobody keeps."""
    source = one_dive(max_depth=18.0)
    data = write_uddf(source).data
    assert compared(data) == compared(data.replace(b"<version>", b"<version>9.9.9-", 1))
    assert compared(data) != compared(data.replace(b"<greatestdepth>18", b"<greatestdepth>19"))


def test_a_control_character_never_reaches_the_file(schema) -> None:
    """JSON admits every C0 control in a string and XML 1.0 forbids most of them outright,
    even escaped — so one in a note would make the whole document unparseable, which is the
    loudest form of the failure this writer is otherwise careful about."""
    source = one_dive(notes="before\x07after")
    text = written(source, schema)
    assert "\x07" not in text
    assert read_back(source)["dives"][0]["notes"] == "beforeafter"


def test_the_document_declares_the_uddf_namespace_and_version(schema) -> None:
    text = written(document(), schema)
    assert '<uddf xmlns="http://www.streit.cc/uddf/3.2/" version="3.2.2">' in text
    assert "<type>converter</type>" in text


# -- the fold: one `<divecomputer>` per computer ----------------------------------------

# `docs/uddf-writing.md` is the predicate, and these are its legs one at a time. What each
# is defending against is in the docstring; the corpus reaches only two of them.

GEAR_TWO = "0198a6f0-9999-7005-8000-000000000005"


def _computer(**members: Any) -> dict[str, Any]:
    return {"uuid": GEAR_UUID, "name": "Ocean", "type": "computer", **members}


def _computers(text: str) -> list[str]:
    """The `id` of every `<divecomputer>` in a written file, in document order."""
    return re.findall(r'<divecomputer id="([^"]+)"', text)


def test_a_linked_gear_item_and_a_device_with_one_serial_are_one_element(schema) -> None:
    """The serial leg, which `fixtures/write/uddf/opendiving.divejson` is the corpus's pair for."""
    source = document(
        gear=[_computer(brand="Suunto", serial="42")],
        dives=[
            {
                "uuid": DIVE_UUID,
                "started_at": STARTED_AT,
                "gear_uuids": [GEAR_UUID],
                "recordings": [{"device": {"brand": "Suunto", "model": "Suunto Ocean", "serial": "42"}}],
            }
        ],
    )
    text = written(source, schema)
    assert _computers(text) == [f"gear-{GEAR_UUID}"]
    assert "<model>Suunto Ocean</model>" in text and "<serialnumber>42</serialnumber>" in text


def test_serials_that_differ_mean_different_computers_with_no_fall_through(schema) -> None:
    """Two Suunto Oceans, each plausibly named `Suunto Ocean` with brand `Suunto`.

    Without this leg they fold on the label and one machine's serial goes out on the
    other's element — which is a logbook saying the diver owns a computer they do not.
    """
    source = document(
        gear=[_computer(name="Suunto Ocean", brand="Suunto", serial="42")],
        dives=[
            {
                "uuid": DIVE_UUID,
                "started_at": STARTED_AT,
                "gear_uuids": [GEAR_UUID],
                "recordings": [{"device": {"brand": "Suunto", "name": "Suunto Ocean", "serial": "43"}}],
            }
        ],
    )
    text = written(source, schema)
    assert _computers(text) == [f"gear-{GEAR_UUID}", "device-0"]
    assert "<serialnumber>42</serialnumber>" in text and "<serialnumber>43</serialnumber>" in text


def test_a_device_carrying_only_a_brand_matches_nothing(schema) -> None:
    """`label_D` absent means no fold, whatever else matches: folding a bare Suunto into
    "any Suunto computer the diver owns" is a guess, and the fold does not guess."""
    source = document(
        gear=[_computer(brand="Suunto")],
        dives=[
            {
                "uuid": DIVE_UUID,
                "started_at": STARTED_AT,
                "gear_uuids": [GEAR_UUID],
                "recordings": [{"device": {"brand": "Suunto"}}],
            }
        ],
    )
    assert _computers(written(source, schema)) == [f"gear-{GEAR_UUID}", "device-0"]


def test_brands_that_disagree_do_not_fold_and_an_absent_one_disagrees_with_nothing(schema) -> None:
    source = document(
        gear=[_computer(brand="Suunto"), {"uuid": GEAR_TWO, "name": "Perdix", "type": "computer"}],
        dives=[
            {
                "uuid": DIVE_UUID,
                "started_at": STARTED_AT,
                "gear_uuids": [GEAR_UUID, GEAR_TWO],
                "recordings": [
                    {"device": {"brand": "Garmin", "name": "Ocean"}},
                    {"device": {"brand": "Shearwater", "name": "Perdix"}},
                ],
            }
        ],
    )
    # The first disagrees on the brand and takes an element of its own; the second meets a
    # gear item with no brand at all, which disagrees with nothing.
    assert _computers(written(source, schema)) == [f"gear-{GEAR_UUID}", f"gear-{GEAR_TWO}", "device-0"]


def test_a_recording_whose_dive_does_not_link_the_item_takes_its_own_element(schema) -> None:
    """The link leg. A folded element reaches a dive only through the `<equipmentused>`
    link that dive's own `gear_uuids` produced, so folding here would drop the device from
    the file altogether — nothing on the dive would point at the element holding it."""
    source = document(
        gear=[_computer(serial="42")],
        dives=[
            {
                "uuid": DIVE_UUID,
                "started_at": STARTED_AT,
                "recordings": [{"device": {"name": "Ocean", "serial": "42"}}],
            }
        ],
    )
    text = written(source, schema)
    assert _computers(text) == [f"gear-{GEAR_UUID}", "device-0"]
    assert '<link ref="device-0" />' in text

    # And both facts survive the trip back: the computer that recorded the dive, and the
    # kit item — read back as a second one, which is the documented exception.
    back = read_back(source)
    assert recorded(back)["device"] == {"name": "Ocean", "serial": "42"}
    assert len(back["gear"]) == 2


def test_one_computer_recording_two_dives_is_two_recordings_and_one_element(schema) -> None:
    """The devices fold with each other first. Read gear-first, this offers the kit item
    two candidates and the cardinality rule reads one of them as a tie."""
    source = document(
        gear=[_computer(serial="42")],
        dives=[
            {
                "uuid": DIVE_UUID,
                "started_at": STARTED_AT,
                "gear_uuids": [GEAR_UUID],
                "recordings": [{"device": {"name": "Ocean", "serial": "42"}}],
            },
            {
                "uuid": SITE_UUID,
                "started_at": STARTED_AT,
                "gear_uuids": [GEAR_UUID],
                "recordings": [{"device": {"name": "Ocean", "serial": "42", "firmware": "2.4.1"}}],
            },
        ],
    )
    assert _computers(written(source, schema)) == [f"gear-{GEAR_UUID}"]


def test_two_different_computers_claiming_one_kit_item_is_a_tie_and_is_reported(schema) -> None:
    """At most one device record per gear item: the first in document order wins it and
    the loser keeps an element of its own, because a fold is not a merge."""
    source = document(
        gear=[_computer()],
        dives=[
            {
                "uuid": DIVE_UUID,
                "started_at": STARTED_AT,
                "gear_uuids": [GEAR_UUID],
                "recordings": [
                    {"device": {"name": "Ocean", "serial": "42"}},
                    {"device": {"name": "Ocean", "serial": "43"}},
                ],
            }
        ],
    )
    text = written(source, schema)
    assert _computers(text) == [f"gear-{GEAR_UUID}", "device-0"]
    assert "<serialnumber>42</serialnumber>" in text
    assert any("takes an element of its own" in message for _, _, message in notes(source))


def test_one_computer_answering_to_two_kit_items_is_the_other_tie(schema) -> None:
    """The other shape the cardinality rule refuses, and it loses something else: there is
    one `<divecomputer>` for the device and the leftover kit items stay plain entries,
    where the tie above leaves a second computer with an element of its own."""
    source = document(
        gear=[_computer(), {"uuid": GEAR_TWO, "name": "Ocean", "type": "computer"}],
        dives=[
            {
                "uuid": DIVE_UUID,
                "started_at": STARTED_AT,
                "gear_uuids": [GEAR_UUID, GEAR_TWO],
                "recordings": [{"device": {"name": "Ocean", "serial": "42"}}],
            }
        ],
    )
    text = written(source, schema)
    assert _computers(text) == [f"gear-{GEAR_UUID}", f"gear-{GEAR_TWO}"]
    assert text.count("<serialnumber>42</serialnumber>") == 1
    assert any("the rest are written as the kit entries they are" in message
               for _, _, message in notes(source))


def test_an_unmatched_device_id_is_not_a_uuid(schema) -> None:
    """An id built from a dive's uuid would come back as a gear item wearing that dive's
    identity, which §5.3 forbids outright — so the scheme is deliberately positional."""
    source = one_dive(device={"name": "Perdix 2"})
    text = written(source, schema)
    assert '<divecomputer id="device-0">' in text
    assert '<manufacturer id="mfr-device-0">' not in text  # no brand, so no manufacturer
    assert DIVE_UUID not in _computers(text)[0]


def test_a_nameless_device_gets_an_empty_name_and_comes_back_as_no_gear_item(schema) -> None:
    """Outside the exception rather than a second one: `<name>` is mandatory on the element,
    an empty one reads as no name, and §6.12 drops a nameless piece."""
    source = one_dive(device={"model": "Perdix 2"})
    assert "<name />" in written(source, schema)
    back = read_back(source)
    assert "gear" not in back
    assert recorded(back)["device"] == {"model": "Perdix 2"}


def test_the_primary_recordings_counter_is_the_dives_internal_dive_number(schema) -> None:
    source = one_dive(device={"name": "Ocean", "dive_number": 118})
    text = written(source, schema)
    assert "<internaldivenumber>118</internaldivenumber>" in text
    assert recorded(read_back(source))["device"]["dive_number"] == 118


def test_a_device_counter_of_zero_is_not_written(schema) -> None:
    """`xs:positiveInteger` where §6.4b floors the counter at 0 — the same trade
    `<divenumber>` already makes: a zero there invalidates the whole document."""
    source = one_dive(device={"name": "Ocean", "dive_number": 0})
    assert "<internaldivenumber>" not in written(source, schema)
    assert "the device's counter is 0" in messages(source, "dives/0/recordings/0/device")[0]


def test_a_later_recordings_counter_has_nowhere_to_go(schema) -> None:
    """UDDF records one counter per dive and the reader gives it to the first link."""
    source = one_dive(
        recordings=[
            {"device": {"name": "Ocean", "dive_number": 118}},
            {"device": {"name": "Perdix", "dive_number": 9}},
        ]
    )
    text = written(source, schema)
    assert text.count("<internaldivenumber>") == 1 and "<internaldivenumber>118</internaldivenumber>" in text
    assert any(
        "this device's counter has nowhere to go" in message
        for message in messages(source, "dives/0/recordings/1/device")
    )


def test_a_second_recording_is_dropped_with_its_device_kept(schema) -> None:
    """UDDF gives a dive one `<samples>`, so what was worn is kept even though what it
    sampled cannot be."""
    source = one_dive(
        recordings=[
            {"device": {"name": "Ocean"}, "profile": {"duration": 60_000, "depth": {"times": [0], "values": [500]}}},
            {"device": {"name": "Perdix"}, "profile": {"duration": 60_000, "depth": {"times": [0], "values": [510]}}},
        ]
    )
    text = written(source, schema)
    assert text.count("<samples>") == 1 and "<depth>5</depth>" in text
    assert _computers(text) == ["device-0", "device-1"]
    assert any(
        "UDDF holds one profile per dive" in message
        for message in messages(source, "dives/0/recordings/1")
    )


def test_the_primary_recordings_surface_pressure_is_the_dives(schema) -> None:
    """UDDF states one `<surfacepressure>` per dive, and the reader gives it back to the first
    recording — so it is written from there, and a later recording's goes with that
    recording, which is reported dropped whole."""
    source = one_dive(
        recordings=[
            {"device": {"name": "Ocean"}, "surface_pressure": 1.013},
            {"device": {"name": "Perdix"}, "surface_pressure": 1.009},
        ]
    )
    text = written(source, schema)
    assert text.count("<surfacepressure>") == 1 and "<surfacepressure>101300</surfacepressure>" in text
    assert recorded(read_back(source))["surface_pressure"] == 1.013
    assert not any("surface_pressure" in message for message in messages(source, "dives/0/recordings/0"))
    assert any("UDDF holds one profile per dive" in message for message in messages(source, "dives/0/recordings/1"))


def test_a_recordings_salinity_and_oxygen_clocks_have_no_slot(schema) -> None:
    """UDDF's per-waypoint `<cns>` is a channel and not the clock's two ends, and its one
    density sits on a recalculated profile — so neither is a home for these, and each is
    reported from the record rather than dropped quietly."""
    readouts = {"salinity": "en13319", "cns_start": 4.5, "cns_end": 61.0, "otu_start": 0, "otu_end": 88.5}
    source = one_dive(recordings=[{"device": {"name": "Ocean"}, **readouts}])
    text = written(source, schema)
    assert "en13319" not in text and "<cns>" not in text
    back = recorded(read_back(source))
    assert not any(member in back for member in readouts)
    reported = " ".join(messages(source, "dives/0/recordings/0"))
    for member in readouts:
        assert member in reported, member


def test_a_date_only_start_goes_out_as_the_bare_date_and_comes_back_one(schema) -> None:
    """`<datetime>2002-06-18</datetime>` is UDDF's documented spelling for an omitted time of
    day, though its XSD types the element `xs:dateTime` — so the schema pass here widens the
    spelling for itself alone (`helpers.for_the_xsd`). Midnight would be a time the document
    never had, and nothing is lost, so nothing is reported."""
    source = one_dive(started_at="2002-06-18")
    text = written(source, schema)
    assert "<datetime>2002-06-18</datetime>" in text
    assert read_back(source)["dives"][0]["started_at"] == "2002-06-18"
    assert not any("started_at" in message or "datetime" in message for _, _, message in notes(source))


def test_the_xsd_refuses_the_bare_date_the_pass_widens(schema) -> None:
    """What the widening is for, pinned: without it the file fails `xs:dateTime`, which is
    the disagreement `docs/uddf-writing.md` records rather than a defect in the writer."""
    with pytest.raises(xmlschema.XMLSchemaValidationError):
        schema.validate(write_uddf(one_dive(started_at="2002-06-18")).data.decode("utf-8"))


def test_a_recordings_own_start_and_files_have_no_slot(schema) -> None:
    """`<datetime>` stays the dive's: §6.2's `started_at` is the logbook's, and that is
    what every reader of a UDDF file expects to find there."""
    source = one_dive(
        recordings=[
            {
                "device": {"name": "Ocean"},
                "started_at": "2026-04-17T11:50:00+02:00",
                "source_files": [{"uuid": GEAR_TWO, "filename": "dive.fit", "byte_size": 10, "digest": "x" * 64}],
            }
        ]
    )
    text = written(source, schema)
    assert f"<datetime>{STARTED_AT}</datetime>" in text
    reported = messages(source, "dives/0/recordings/0")
    assert any("started_at" in message for message in reported)
    assert any("source_files" in message for message in reported)


def test_a_gear_item_that_is_not_a_computer_still_carries_its_serial(schema) -> None:
    """`<serialnumber>` is on `equipmentPieceType`, which is the breadth §6.12 gives it."""
    source = document(gear=[{"uuid": GEAR_UUID, "name": "MK25", "type": "regulator", "serial": "R-9"}])
    assert "<serialnumber>R-9</serialnumber>" in written(source, schema)
    assert read_back(source)["gear"][0]["serial"] == "R-9"


def test_a_devices_firmware_is_reported_on_every_export_that_has_one(schema) -> None:
    """`equipmentPieceType` carries no firmware element at all."""
    source = one_dive(device={"name": "Ocean", "firmware": "2.4.1"})
    written(source, schema)
    assert any(
        "no slot for firmware" in message
        for message in messages(source, "dives/0/recordings/0/device")
    )


def test_a_kit_computer_linked_ahead_of_the_recordings_own_is_reported(schema) -> None:
    """UDDF gives a dive one `<samples>` and one `<internaldivenumber>` and a reader takes
    both off the **first** `<divecomputer>` the dive links — while the links come from the
    kit list in the diver's own order, with the unfolded devices appended after them.

    So a dive that lists an old computer it no longer wears, on a dive some other computer
    recorded, sends the profile and the counter back on the old one. Reordering the links
    is not open: `<equipmentused>` is the diver's own list and its order is a member of the
    document, so this is a loss to name rather than a bug to route around.
    """
    source = document(
        gear=[{"uuid": GEAR_UUID, "name": "Old Puck", "brand": "Mares", "type": "computer"}],
        dives=[
            {
                "uuid": DIVE_UUID,
                "started_at": STARTED_AT,
                "gear_uuids": [GEAR_UUID],
                "recordings": [
                    {
                        "device": {"name": "Ocean", "brand": "Suunto", "serial": "S1", "dive_number": 118},
                        "profile": {"duration": 60_000, "depth": {"times": [0, 60_000], "values": [0, 500]}},
                    }
                ],
            }
        ],
    )
    written(source, schema)
    assert any(
        "come back on that computer instead" in message for message in messages(source, "dives/0")
    )

    # And the report is not merely decorative: this is what actually comes back.
    back = read_back(source)
    assert recorded(back)["device"]["name"] == "Old Puck"
    assert recorded(back, 1)["device"]["name"] == "Ocean"


def test_a_dive_whose_links_run_in_its_recordings_order_is_not_reported(schema) -> None:
    """The ordinary case, and both corpus pairs: the first link is the primary's element."""
    source = document(
        gear=[_computer(serial="42")],
        dives=[
            {
                "uuid": DIVE_UUID,
                "started_at": STARTED_AT,
                "gear_uuids": [GEAR_UUID],
                "recordings": [
                    {"device": {"name": "Ocean", "serial": "42"}, "profile": {"duration": 0,
                     "depth": {"times": [0], "values": [0]}}}
                ],
            }
        ],
    )
    written(source, schema)
    assert not any(
        "come back on that computer instead" in message or "in a different order" in message
        for message in messages(source, "dives/0")
    )


def test_recordings_that_come_back_reordered_are_reported(schema) -> None:
    """A recording has no uuid (§5.3), so its position is the only thing that says it is
    the primary — and the links run in the kit list's order with the unfolded devices
    appended after, which is a fact about the gear list rather than about the recordings.

    Here the middle recording's computer is in nobody's kit list, so its element is
    appended last and the third recording's comes back second.
    """
    source = document(
        gear=[_computer(), {"uuid": GEAR_TWO, "name": "Perdix", "type": "computer"}],
        dives=[
            {
                "uuid": DIVE_UUID,
                "started_at": STARTED_AT,
                "gear_uuids": [GEAR_UUID, GEAR_TWO],
                "recordings": [
                    {"device": {"name": "Ocean"}},
                    {"device": {"name": "Puck"}},
                    {"device": {"name": "Perdix"}},
                ],
            }
        ],
    )
    written(source, schema)
    assert any("come back in a different order" in message for message in messages(source, "dives/0"))
    assert [recorded(read_back(source), index)["device"]["name"] for index in range(3)] == [
        "Ocean",
        "Perdix",
        "Puck",
    ]


def test_a_dive_with_no_recordings_at_all_reports_nothing_about_its_computer(schema) -> None:
    """The ordinary hand-logged dive in a logbook whose owner listed their computer.

    Nothing was recorded, so nothing was dropped: the element comes back as a recording
    the document never had, which is the gain `docs/uddf-writing.md` documents and does
    not report.
    """
    source = document(
        gear=[_computer()],
        dives=[{"uuid": DIVE_UUID, "started_at": STARTED_AT, "gear_uuids": [GEAR_UUID]}],
    )
    written(source, schema)
    assert not any(
        "come back on that computer instead" in message or "come back in a different order" in message
        for message in messages(source, "dives/0")
    )


def test_a_kit_computer_no_recording_answers_to_is_a_gain_and_is_silent(schema) -> None:
    """The gain sitting *after* the first link, which is the case the order check has to
    look past rather than through.

    A diver's kit list holds two computers and this dive was recorded on one of them. The
    written file links both, so the read-back carries a recording the document never had —
    a gain, like the gear item in `docs/uddf-writing.md`'s documented exception — while the
    recording that did go out comes back exactly where it started. Comparing the whole link
    list against the recordings' own elements would call that a reordering and tell the
    diver their primary recording had moved, on the most ordinary two-computer logbook
    there is.
    """
    source = document(
        gear=[_computer(), {"uuid": GEAR_TWO, "name": "Perdix", "type": "computer"}],
        dives=[
            {
                "uuid": DIVE_UUID,
                "started_at": STARTED_AT,
                "gear_uuids": [GEAR_UUID, GEAR_TWO],
                "recordings": [
                    {
                        "device": {"name": "Ocean"},
                        "profile": {"duration": 60_000, "depth": {"times": [0, 60_000], "values": [0, 500]}},
                    }
                ],
            }
        ],
    )
    written(source, schema)
    assert not any(
        "come back in a different order" in message or "come back on that computer instead" in message
        for message in messages(source, "dives/0")
    )
    back = read_back(source)
    assert recorded(back)["device"] == {"name": "Ocean"}
    assert recorded(back)["profile"]["depth"]["values"] == [0, 500]
    assert recorded(back, 1)["device"] == {"name": "Perdix"}
