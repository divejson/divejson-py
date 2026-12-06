# Changelog

Notable changes to the DiveJSON tools for Python. The format's own version
(`major.minor`, declared in every document) is what readers and writers depend on, and it
is versioned in [the specification repository](https://github.com/divejson/divejson);
this file is about the package, whose version moves independently.

## Unreleased

- **A diver carries `memberships`.** §6.1 of
  [the specification](https://github.com/divejson/divejson/blob/main/spec/divejson.md) gives the
  diver the agencies, federations and clubs they belong to: a free-text `organisation`, a
  `number` and a `website`. The UDDF writer reports them as not written. No reader produces the
  member yet.

## 0.39.0

- **A contact carries `external_ids`.** §6.18 of
  [the specification](https://github.com/divejson/divejson/blob/main/spec/divejson.md) gives a
  contact the party's entries in registries outside the logbook, the External Id a dive site and
  a species already carry. `divejson validate` refuses one registry entry listed twice on a
  contact, compared on the registry and the identifier alone, as it does on a site and a species.
  The UDDF writer reports a contact's entries as not written, neither a `<divebase>` nor a
  `<shop>` having a slot for one. No reader produces the member.

## 0.38.0

- **Breaking: every homepage of a contact and of a buddy is read as a link, and the finding
  codes `website_unreadable`, `website_too_long` and `website_beyond_first` are retired.**
  [The specification](https://github.com/divejson/divejson/blob/main/spec/divejson.md) gives
  contacts, people, courses, gear items and trips `links`, an ordered list of addresses each
  with an optional label, and retires a contact's `website`, so `divejson validate` refuses a
  contact carrying one. The UDDF reader reads every `<homepage>` in a contact's or a buddy's
  `<contact>` block as a link, in file order, judging each alone: one with no scheme is
  reported as `link_unreadable` and one past 512 characters as `link_too_long`, and the rest
  keep their order. Nothing is left out for coming second any more, so `website_beyond_first`
  has no replacement. The UDDF writer writes one `<homepage>` per link of a contact and of a
  person, in list order, and reports each label, and a gear item's or a trip's links, as not
  written.

## 0.37.0

- **The gear types `undergarment`, `tech_shorts` and `slate`.** §6.12 of
  [the specification](https://github.com/divejson/divejson/blob/main/spec/divejson.md)
  names what is worn under a drysuit for warmth, the pocket shorts worn over a suit, and
  anything a diver writes on underwater, and says that a `vest` is the neoprene layer worn
  with a wetsuit, so `divejson validate` accepts the three. The UDDF writer writes each as a
  `<variouspieces>`, which reads back as `other`, and reports the type as one that did not
  survive; an undergarment and the shorts are not written as a `<suit>`, which the reader
  would bring back as a wetsuit. The reader does not change.

## 0.36.0

- **Breaking: the certification and course agencies gain `cdaa`, `isc` and `ise`, and give up
  `saa` and `efr`.** §6.16 of
  [the specification](https://github.com/divejson/divejson/blob/main/spec/divejson.md) adds the
  Cave Divers Association of Australia, International Scuba Certification and InnerSpace
  Explorers, arriving with the schema. `divejson validate` refuses a document carrying either
  retired value: the Sub-Aqua Association is the UK's CMAS federation, so its card is `cmas`,
  and Emergency First Response is a brand of PADI, so its card is `padi`. No reader or writer
  here names an agency, so nothing a converter produces moves.

## 0.35.2

- **Garmin Connect FIT exports keep their samples when the session precedes them.**
  The reader carries the native no-decompression time and time to surface in seconds,
  ppO₂ in hundredths of a bar and CNS in tenths of a percent. Events keep their own
  timestamps on the samples' recording origin, including between samples and after the
  last sample, without extending the profile duration. A summary-first export with
  multiple sessions is refused with a request to export each dive separately, rather
  than silently losing samples or mixing untimed gas definitions. The anonymised Garmin
  Connect fixture covers both gases, the four channels, gas switches and dive alerts.

## 0.35.1

- **Reading a measurement takes linear time in every reader.** Subsurface's measured
  attributes and the figures typed into a Shearwater Cloud logbook were split with patterns
  that backtrack quadratically on a long run of letters or digits; both are now scanned
  without backtracking, and a value over 64 characters is not a number and is dropped and
  reported as one. The Shearwater Cloud XML sniff's start-tag pattern is linear too.
- **A `<!DOCTYPE>` is refused before the parser reads anything.** The refusal used to come
  from the parser's own hook, which surfaces only after the whole buffer has been parsed —
  entity references in the content included. The prolog is now scanned first, and the
  document is fed in 64 KiB pieces behind it. The scan, like the sniff's `root_name`, reads
  UTF-16 without a byte-order mark, as the parser does.

## 0.35.0

- **The readers carry the diver's heart rate, and the UDDF writer sends it back as a pulse
  rate.** The profile's new `heart_rate` is whole beats per minute. The Suunto app's JSON
  reader takes `HR`, which is hertz over a whole beat, times 60; the FIT reader takes
  `record.heart_rate` as it stands; the UDDF writer emits `<pulserate>` in beats per second
  and the UDDF reader takes it back. Settled against a Suunto Ocean dive recorded with its
  wrist sensor on, now a pair in the Suunto JSON and FIT directories. A heart rate of zero is
  a sensor that caught no beat: it is left out and reported, in words that say zero, under the
  new code `zero_readings`. Subsurface's `heartbeat` and UDDF 3.2.3's `<heartrate>` are not
  read yet, no file in hand carrying either.

## 0.34.0

- **Shearwater Cloud's database reader reads the logbook the diver typed**, settled against a
  decompression dive whose dive-details form was filled before export, now a pair in each
  Shearwater directory. Site and Location become a site and Buddy one person, written as the
  document's `sites` and `people` for the first time and identified by the pair and the
  case-folded name; the five notes columns become labelled paragraphs; Visibility,
  AirTemperature, Weather and Platform are read where the file states their meaning and unit,
  `Sunny` as clear skies and reported `resolved` under the new code `sunny_read_as_clear`.
  Every other filled column is reported with what it records — the typed tank pressures and
  tank size tied to no cylinder, the weight with no unit, the rest with no place in the
  logbook. **Both Shearwater readers keep a no-decompression time of 0 with no stop** as a
  reading on every sample but the log's first, where the device counts down before a stop;
  `stop_and_ndl` and `decoded_sample` take the sample's place as `first`. A ceiling of 0 stays
  no ceiling, beside a recorded stop too.

## 0.33.0

- **Shearwater Cloud's database and XML exports are read.** `shearwater_db` reads the SQLite
  file Shearwater Cloud Desktop's *Export Whole Database* writes — every dive of the account,
  each decoded from the dive computer's own compressed log, since the file's decoded tables
  are empty — and `shearwater_xml` the one-dive XML export, Shearwater's own decoding of the
  same log, read through the same column rules and used by the tests as the database
  decoder's oracle. Both write the brand Shearwater's UDDF export writes, so one computer read
  from any of the three is one device. Their mapping documents are
  `docs/shearwater-db-mapping.md` and `docs/shearwater-xml-mapping.md`, with a pair each.
- **`convert` takes a `max_inflated_size`**, the caller's cap on what a source may unpack to
  beyond its own bytes, carried to every adapter as the scope's `InflationBudget` and shared
  by an archive's members. `divejson.shearwater_db_declared_size` reads what a database's logs
  declare without unpacking any, for a caller budgeting a batch.
- **The package needs Python 3.11 or newer.** The database reader opens SQLite from bytes with
  `sqlite3.Connection.deserialize` and caps it with `Connection.setlimit`, both new in 3.11;
  Python 3.10 reached its end of life on 2026-10-01.
- **A number past the interpreter's digit limit is no number in every reader**, on a Python
  built with only the pure-Python `decimal`, where it used to raise a `ValueError` past the
  converter's own errors.

## 0.32.0

- **A contact carries its position.** §6.18 of
  [the specification](https://github.com/divejson/divejson/blob/main/spec/divejson.md)
  gives a contact an OPTIONAL `position` — where its door, pier or mooring is — so
  `divejson validate` accepts one. UDDF's dive base and shop have no `<geography>` and their
  address carries no coordinates, so the UDDF writer leaves the position out and reports it
  dropped, as it does a contact's `created_at`. The reader does not change.

## 0.31.0

- **A finding names its code and the member it is about, in a diver's words.** `Note` gains
  `code`, the stable name of the habit it reports, and `member`, the document path of the
  value it is about — `dives/0/cylinders/0/oxygen` — or `None` for a record or a file as a
  whole; both are keyword fields with defaults, so a `Note` built positionally still is.
  `divejson.NOTE_CODES` maps every code a reader raises to what it names, `NoteGroup` carries
  its notes' code, and `divejson convert` prints it beside the kind. Every reader's sentence
  is reworded for the diver reading an import: none cites a section of the specification,
  writes a member in code form or speaks of readers, channels or "the format", and a
  `<!DOCTYPE>` refusal no longer cites one either. An application matching sentences matches
  codes instead, since the sentences are free to move and the codes are not. Under an
  archive a member is re-indexed with its dive, as `extensions.divejson.inferred` is, and
  every `inferred` finding names a member that list carries. A writer's notes carry neither.
  For an adapter: the `Reporter` a helper reports through takes `code` as a required keyword
  and `member` as an optional one, and `capped` takes the value's `label` where it took
  `member`.

## 0.30.0

- **A conversion says where each record it carried came from.** `Conversion.sources` maps
  the `uuid` of the diver and of every row the document carries to the path in the source
  it was read from, in the form a note's `where` takes, archive member included. A note
  counts the source's records and a document only the ones it carries, so where a reader
  skips a dive — no start time, an id another dive took — source `dive/N` and the
  document's dive N part, and `sources` is how a note is joined to the record it concerns.
  No two records share a path, so the SSRF reader now places a person at the name that first
  named them — `dive/N/buddy/K`, `dive/N/divemaster/K` — rather than at the dive, and reports
  what it drops of a person's name there too. Every reader fills `sources`; the field is
  required, so code constructing a `Conversion` itself passes one.

## 0.29.0

- **A sighting carries an abundance band, and never both a band and a count.** §6.3a of
  [the specification](https://github.com/divejson/divejson/blob/main/spec/divejson.md)
  gives a sighting `abundance`, one of `few` (2 to 10), `many` (11 to 100) or `abundant`
  (101 and more), for a diver who read how many there were in a band rather than as a
  number; one animal stays `count: 1`. `divejson validate` accepts the band and refuses a
  sighting carrying both it and a count, a rule the schema holds. The UDDF writer loses a
  dive's sightings whole, as before, and the reader does not change.

## 0.28.0

- **The gear types `backplate` and `wing`.** §6.12 of
  [the specification](https://github.com/divejson/divejson/blob/main/spec/divejson.md)
  names a backplate-and-wing rig's parts apart, while a `bcd` stays the general word for a
  buoyancy compensator, so `divejson validate` accepts both. The UDDF writer writes a wing
  as a `<buoyancycontroldevice>`, which reads back as `bcd`, and a backplate as a
  `<variouspieces>`, which reads back as `other`; each is reported as a type that did not
  survive. The reader does not change.

## 0.27.0

- **Breaking: a species' registry entries are its `external_ids`, and `aphia_id` and
  `wikidata_qid` are removed.** §6.11 of
  [the specification](https://github.com/divejson/divejson/blob/main/spec/divejson.md)
  gives a species the list a dive site carries, so one document spells one registry one way,
  and the format names a third registry, `worms`, whose identifier is the AphiaID's digits.
  A species carries at most one `worms` entry and is identified by a name or by one entry
  under any registry. `divejson validate` refuses a species carrying either old member as an
  undefined one, and one registry entry listed twice on a species as it does on a site;
  a `worms` entry on any record, a site's included, is held to the digits where it was
  carried as written before. Moving `"aphia_id": 127160` to
  `"external_ids": [{"registry": "worms", "identifier": "127160"}]` is the whole fix, and a
  `wikidata_qid` becomes a `wikidata` entry the same way.

## 0.26.0

- **A cylinder links the gear item it is, the gear item carries the vessel's facts, and a
  service rule can run on hours of diving.** The format gains a cylinder's `gear_uuid`, a
  gear item's `volume`, `working_pressure`, `material` and `dive_time`, a schedule's
  `interval_hours`, `dive_time_at_start` and `next_due_at_dive_time`, a record's
  `dive_time_at_service`, and the gear types `rebreather`, `transmitter` and `scooter`.
  `divejson validate` refuses a cylinder linking a gear item the document lacks, and one
  dive's cylinders linking one gear item twice. The UDDF reader reads a `<tank>`'s
  `<tankmaterial>` and `<tankvolume>` into its gear item, `<rebreather>` and `<scooter>` as
  themselves, and every `<link>` of a `<tankdata>` rather than the first, so a tank link
  ahead of the mix no longer costs the cylinder its gas and its pressure channel; a
  `<tankdata>` with no volume of its own takes its linked tank's, and a second vessel on one
  cylinder or one vessel on two of a dive's cylinders keeps one link and reports the rest.
  The writer writes the two `<tank>` children, the vessel as a second `<link>` on the
  cylinder's `<tankdata>` with the cylinder's own volume kept beside it, and a rebreather
  and a scooter as their own elements.

## 0.25.0

- **Breaking: a dive's time in the water is `submerged_time`, and `duration` is the
  profile's alone.** §6.2 of
  [the specification](https://github.com/divejson/divejson/blob/main/spec/divejson.md)
  renames the dive's member with its definition unchanged, because one word named two
  quantities in two units — the dive's seconds and a profile's milliseconds — and beside
  `started_at` it read as the end time minus the start, which it is not. Every reader writes
  the figure under the new name, the FIT reader lists a derived one as
  `dives/0/submerged_time`, `InWater.duration` is `InWater.submerged_time`, and the UDDF
  writer writes it to `<diveduration>` as before. `divejson validate` and `convert` refuse a
  dive carrying `duration` as an undefined member, which they accepted before; renaming the
  key is the whole fix.

## 0.24.0

- **Breaking: the profile's `temperature` channel is hundredths of a degree Celsius.** §5.1
  of [the specification](https://github.com/divejson/divejson/blob/main/spec/divejson.md)
  moves the channel from tenths, because a dive computer's own export states a temperature to
  0.01 K. Every reader scales the decimal its source wrote by a hundred and rounds once, so a
  Suunto Ocean's 301.86 K is `2871` where it was `287`, and a coarser source fills the grain
  with zeros — a D5's 23.6 °C is `2360`, a FIT's whole 27 °C is `2700`. The member keeps its
  name and type, so a document written in tenths still validates and reads ten times too
  cold; this package's converters wrote every such document up to this release. The UDDF
  writer turns hundredths back into Kelvin exactly, so every file it writes is unchanged.
  Pressure, CNS and every other channel keep their scales: `converter.TENTHS_PER_UNIT` still
  scales those, and `converter.HUNDREDTHS_PER_DEGREE` is the temperature channel's.

## 0.23.0

- **Breaking: a diver carries no handle, and `username` is removed.** §6.1 of
  [the specification](https://github.com/divejson/divejson/blob/main/spec/divejson.md) keeps
  the diver's name and the ways they are reached, a username being the handle one application
  knows them by — meaningful at no other host, and never applied by a reader. `divejson
  validate` refuses a diver carrying `username` as an undefined member, which it accepted
  before.

## 0.22.0

- **The FIT reader derives a dive's time in the water and its mean depth where the file
  states neither.** A `session`'s elapsed time and mean depth are the activity's: on a Suunto
  Ocean they run on through the five minutes the watch waits at the surface before closing
  the dive, and no Suunto-app export writes a `dive_summary`. So `duration` is now
  `dive_summary.bottom_time`, else the time the depth samples spend deeper than 1.2 m, else
  the session's elapsed time; `avg_depth` is `dive_summary.avg_depth`, else the
  time-weighted mean over that same time, else the session's. A derived figure is
  `inferred` and listed; the session's stand in unmarked. The Ocean fixture's 4302 s and
  19.43 m become 4010 s and 20.84 m against its JSON twin's stated 4001 s and 20.87 m. The
  arithmetic mean of every depth sample, the old last resort, is gone. The derivation is
  exported as `in_water`, with its threshold `IN_WATER_DEPTH`, for an application that
  holds a dive's samples already.

## 0.21.0

- **The Suunto JSON and FIT readers take the fix nearest the split that the receiver vouched
  for.** A receiver that has just surfaced logs its first fix before it has settled, and the
  Suunto app's JSON says so: `EHPE`, the receiver's horizontal error in metres, sits beside
  every fix. On each side of the deepest sample the fix taken is now the nearest one, within
  40 s of the fix nearest the split, whose stated error is 10 m or less; where none is, the
  nearest fix stands, as it does wherever a source states no error. FIT's `record.gps_accuracy`
  is read the same way and is untested against a real file, none in hand writing it — so a
  Suunto app FIT export keeps the fix nearest the split, and can place an exit its JSON twin
  does not. A fix taken that is not the nearest is a `resolved` finding at that fix. The error
  is read to choose a fix and not carried, a §6 Position having no member for it.

## 0.20.0

- **The Subsurface reader carries a site's coordinates, notes, description and locality.**
  `@gps` is `position`, latitude first and carried as written; an attribute that is not two
  numbers is dropped and reported with its text, and a pair outside WGS 84 or an exact
  `0.000000 0.000000` is refused as every reader refuses one. `@description` and `<notes>`
  are `notes`, the description first and a blank line between, either alone where the other
  is empty. `<geo>` is `location.name`, composed from the town, its region and its country —
  "Dahab, South Sinai, Egypt" — with no part twice; the ocean and any code the reader does not
  know are not read. A site with a pin and no locality loses the pin when written on to UDDF,
  whose `<geography>` carries coordinates only beside a place name, and the report says so.

## 0.19.0

- **A dive site carries its other names, external ids, depth range, water type, altitude, entry
  types and tags.** §6.10 of
  [the specification](https://github.com/divejson/divejson/blob/main/spec/divejson.md) adds
  `other_names`, `external_ids`, `depth_from`, `depth_to`, `water_type`, `altitude`,
  `entry_types` and `tags`, each OPTIONAL; an external id is a `registry` and an `identifier`,
  whose form the schema fixes for `wikidata` and `openstreetmap`. `divejson validate` refuses a
  site whose `depth_from` exceeds its `depth_to`, a tag listed twice on one site as on a dive,
  an other name that repeats another or the site's own name under the same trimmed, case-folded
  comparison, and one registry entry listed twice on a site — compared on its `registry` and
  `identifier` alone, whatever its `extensions` say.

- **The UDDF reader reads what UDDF holds of them.** `<aliasname>` as `other_names`,
  `<geography><altitude>` as `altitude`, and `<sitedata>`'s `<minimumdepth>` and
  `<maximumdepth>` as the depth range. An alias that repeats the name or an earlier alias is not
  carried; a depth above the surface is dropped, and a shallow end deeper than the deep end
  drops the pair. Every other child of a `<site>`, its `<geography>` and its `<sitedata>` is
  reported by name, once per site, where the reader used to drop it in silence — `<environment>`
  and `<density>` among them, which stay unread.

- **The UDDF writer writes them back** in the schema's order, and reports the external ids, the
  water type, the entry types and the tags, which UDDF's site has no slot for. A site's altitude
  goes with its pin where the site has no locality name, `<geography>` requiring one.

## 0.18.0

- **Breaking: a location has one name, and `full_name` is removed.** §6.9 of
  [the specification](https://github.com/divejson/divejson/blob/main/spec/divejson.md) keeps
  `name`, `position` and `bbox`, `name` being the place as a person writes it — alone, or
  extended outward through its region to its country — so a second, fuller form says nothing
  a reader uses. `divejson validate` refuses a location carrying `full_name` as an undefined
  member.

- **A UDDF trip part's place is its `<geography><location>`.** The reader takes that element
  as the part's `location.name` wherever it has text, and the part's `<name>` only where it is
  blank; a `<name>` that differs is reported, §6.9a giving a part no name of its own, so a
  label such as "Red Sea Liveaboard" is no longer read as the name of a place. A part with no
  `<name>` whose `<location>` has text now keeps its place rather than dropping it. The writer
  puts a part's `location.name` into both slots with its coordinates beside it, so a part with
  a `position` keeps it through the write; a site's locality is written as before, its
  `position` and `bbox` reported.

## 0.17.0

- **A dive carries its type, rating, tags and conditions.** §6.2 of
  [the specification](https://github.com/divejson/divejson/blob/main/spec/divejson.md) adds
  `type`, `rating`, `tags`, `air_temperature`, `current`, `waves`, `weather`, `entry_type` and
  `boat_name`, each OPTIONAL. `divejson validate` refuses a tag listed twice on one dive once
  both are trimmed and case-folded — `night` beside `Night`, `Großes Riff` beside
  `GROSSES RIFF` — which is §3's rule 8 and which the schema's `uniqueItems`, comparing bytes,
  cannot see. The trim is Unicode's White_Space, not what `str.strip()` removes.

- **The UDDF reader reads what UDDF holds of them.** `<airtemperature>` in Kelvin,
  `<apparatus>` as the type, `<platform>` as the entry type, `<current>` and `<rating>`. A
  rating is half of UDDF's 1 to 10, rounded up; it, `very-mild-current` read as `light` and
  `rebreather` read as `closed_circuit` are reported `resolved`, the kind now naming a value
  read onto a coarser scale than the source's. UDDF's boats and `landside`
  fold silently, and `chamber`, `experimental`, `hyperbaric-facility` and `other` are reported
  and not read. No reader derives a dive's type from a recording's mode.

- **The UDDF writer writes them back**, the rating doubled, and reports what UDDF cannot
  spell: `semi_closed` goes out as `rebreather`, which reads back as `closed_circuit`; a
  `freedive` or `snorkel` type and a `boat` or `pool` entry are not written; and the tags, the
  waves, the weather and the boat's name have no slot.

## 0.16.0

- **Breaking: a dive's sightings carry a count and a note.** §6.3a of
  [the specification](https://github.com/divejson/divejson/blob/main/spec/divejson.md)
  replaces a dive's `species_uuids` with `sightings`, a list of `{ species_uuid, count, notes }`
  in the diver's own order, whose optional `count` is a positive integer and absent when the
  diver did not count. `divejson validate` refuses `species_uuids` as an undefined member,
  resolves each sighting's `species_uuid` in `species`, and refuses a species named in two
  sightings of one dive: §3's rule 7 now holds every list of embedded references to what it
  held a `people` list to, two sightings with different counts being two different objects
  to the schema's `uniqueItems`.

- **The UDDF writer says why it writes no sightings.** A dive's sightings and the `species`
  collection are reported with the reason they stay out of `<observations>`, the slot UDDF
  has for them: a `<species>` sits under a class inside `<vertebrata>`, `<invertebrata>` or
  `<flora>`, which the format does not record, and UDDF's spelling for animals of no known
  class, their names in a `<fauna><notes>` paragraph, carries no count and no note.

## 0.15.0

- **Breaking: people are records.** §6.20 of
  [the specification](https://github.com/divejson/divejson/blob/main/spec/divejson.md) adds a
  top-level `people` collection — a name, and optionally an email, a phone and notes —
  referenced from a dive, a trip and a course by a `people` list of `{ person_uuid, role }`,
  whose optional `role` is `buddy`, `guide`, `instructor`, `student` or `companion`, and from a
  certification by `instructor_uuid`. `instructor_name` is gone from a course and a
  certification, so `divejson validate` refuses it as an undefined member; it resolves every
  person reference in `people` and refuses a person listed twice on one host. An archive's
  merge carries the collection, and `converter.person_roles` and `person_members` read the
  vocabulary and the member order off the schema.

- **The UDDF reader reads people.** A `<diver><buddy>` is a person named by `<personal>`'s
  first, middle and last names joined with single spaces, with `<contact>`'s first email and
  first phone and its `<notes>`; a buddy with no name is dropped, and what a buddy carries that
  a person does not — an address, a kit list, a medical record, a membership, a second email —
  is reported. A dive's `<link>` to a buddy names it as a `buddy`, or a `student` where the
  buddy carries `<student/>`, and a link to a dive base's `<guide>` names the guide's buddy as
  the dive's `guide`; a person linked twice is listed once, as `guide` if either link was one,
  and the repeat is reported. A guide no dive links is still reported with its base, and the
  owner is still the diver and never a person.

- **The UDDF writer writes them.** A person is a `<buddy id="person-<uuid>">` after the
  `<owner>`, its name split at the first space into `<firstname>` and `<lastname>`, with its
  phone, email and notes. A dive links its people after its sites and its contact: a `buddy`
  as a plain link, and a `guide` through a `<guide id="guide-<n>">` under the `<divebase>` the
  dive links. A `guide` with no base to hold it, every other role and a reference with no role
  go out as a plain link that reads back as `buddy`, and each is reported, as are a trip's and a
  course's people, which UDDF has no slot for.

- **The Subsurface reader reads a dive's buddies and divemaster.** `<buddy>` is split on
  commas and each trimmed name is a `buddy`; `<divemaster>`, or `<diveguide>`, is one name and
  a `guide`, and makes a buddy of the same name the dive's guide. One person per trimmed,
  case-folded name across the file.

## 0.14.0

- **Breaking: contacts are records.** §6.18 and §6.19 of
  [the specification](https://github.com/divejson/divejson/blob/main/spec/divejson.md) add a
  top-level `contacts` collection — a name, a set of `roles`, a phone, an email, a website, an
  address anchored on its `country`, and notes — referenced by `contact_uuid` from a dive, a
  course, a certification and a service record and by `accommodation_uuid` from a trip part.
  `training_center` is gone from a course and a certification, so `divejson validate` refuses
  it as an undefined member, and it resolves all five references, a part's in `contacts`
  though its name is not theirs (§5.3). An archive's merge carries the collection.

- **The UDDF reader reads contacts.** A `<divebase>` and a `<business><shop>` become contacts
  with the role their slot implies, and a dive's `<link>` to either is its `contact_uuid`. A
  part's `<accomodation>` — `<accommodation>` too — or its `<operator>` is its
  `accommodation_uuid`, folded by trimmed, case-insensitive name into a contact already read;
  an operator takes its part's position in the file as its identity. The name-only base
  nothing points at, which Subsurface writes into every export, is skipped, and what a contact
  carries that the format does not — a price, a rating, an alias — is reported, as are a
  part's vessel, `type` and link and a piece's purchase. `docs/uddf-mapping.md` *Contacts*
  fixes the order `contacts` comes out in.

- **The UDDF writer writes them.** A contact whose roles are exactly `["shop"]` is a
  `<business><shop>` and every other a `<divebase>` ahead of the sites; a dive links its
  contact after its sites; a part carries an `<accomodation id="accommodation-<n>">` copy of
  its contact and a `type` of `boat` or `hotel`. Roles the slots do not say back, a part whose
  contact shares its name with another contact, and a name-only base a reader will take for a
  placeholder are each reported. `converter.contact_roles`, `roles_in_order` and
  `contact_members` read §6.18's vocabulary and member order off the schema.

## 0.13.0

- **Breaking: the profile axis is milliseconds.** §5.1 of
  [the specification](https://github.com/divejson/divejson/blob/main/spec/divejson.md) puts a
  Series' `times`, a profile's `duration` and an event's `time` in milliseconds, where a
  dive's own `duration` and the `ndl` and `tts` readings stay seconds. Every reader multiplies
  its source's seconds by a thousand before rounding, so a fraction the source states keeps
  its place — a Suunto app export's first depth lands at 160 rather than 0 — and two readings
  collide only on one millisecond: `<DIVETIME>30</DIVETIME>` and `<DIVETIME>30.4</DIVETIME>`
  are two samples now. The members keep their names and types, so a document written in
  seconds still validates and reads a thousand times short; this package's converters wrote
  every such document up to this release. The UDDF writer puts `<divetime>` back in seconds
  with a fraction only where the millisecond is not a whole second. Report lines still speak
  seconds (`converter.in_seconds`), and `converter.milliseconds` is the one factor.

- **Breaking: a device's readouts and its salinity sit on the recording.**
  `surface_pressure`, `cns_start`, `cns_end`, `otu_start` and `otu_end` move from the dive to
  §6.4a's recording, and `divejson validate` refuses them on a dive as undefined members.
  Each reader puts them on the recording its file produced; a figure a source states once
  for the whole dive — UDDF's `<surfacepressure>`, Subsurface's `@cns` and `@otu` — goes to
  the primary recording, reported `resolved` where the dive has more than one, and is a
  recording of its own where it has none, a readout now satisfying §3 rule 4 on its own. FIT's
  `dive_settings.water_type` is the recording's `salinity`, and the dive's `water_type` loses
  `en13319`. The UDDF writer takes `<surfacepressure>` from the primary recording and reports
  a recording's salinity and oxygen clocks dropped. `converter.recording` takes `salinity` and
  `readouts`; `converter.onto_primary` is the dive-level rule.

- **Breaking: a dive may start on a date alone.** A UDDF `<datetime>2002-06-18</datetime>` or
  `2002-06-18T`, and a `.ssrf` `@date` with no `@time`, read as the bare date with the time of
  day reported absent, where they read as midnight. `divejson validate` accepts a date in a
  dive's `started_at` and nowhere else. The UDDF writer writes it back as the bare date with
  no report, which the UDDF XSD's `xs:dateTime` refuses; the suite's XSD pass widens that one
  element's spelling for itself alone.

- **Breaking: `po2_limit` is `ppo2_limit`**, the name of the quantity §6.4's `ppo2` channel
  samples. The readers write the new name, the writer reads it, and `divejson validate`
  refuses the old one as an undefined member.

- **Breaking: `notes` has no length cap.** A converter carries a note whole, where it cut one
  at 10 000 characters and reported the rest dropped; `converter.MAX_NOTES` is gone. The
  strings that stay bounded are names, numbers, labels and identifiers.

- **`divejson validate` no longer checks member order.** §4 makes `format` first and
  `version` second a SHOULD, so a document a generic re-serialisation sorted is conforming.
  §3's `gf_low ≤ gf_high` is rule 6, and the converter's report says so.

- **The certification and course agencies gain twenty values**, AIDA among them, arriving
  with the schema. §5.5 now reserves the `divejson` producer key for converters following
  `docs/converting.md`, which is where this package's converters already write.

## 0.12.0

- **A diver carries a portrait.** §6.1 of
  [the specification](https://github.com/divejson/divejson/blob/main/spec/divejson.md) adds
  `portrait_file`, a Stored File (§6.7), and `divejson validate` claims its uuid in the
  document's one identifier space, so a portrait sharing a uuid with any other record is
  refused (§5.3). UDDF carries no portrait in either direction: the reader takes no image
  from `<owner>`, and the writer reports the member rather than writing it.

## 0.11.0

- **Breaking: a diver carries a date of birth, a phone, emergency contacts and insurances,
  and the Diver's strings are bounded.** §6.1 of
  [the specification](https://github.com/divejson/divejson/blob/main/spec/divejson.md) adds
  `born_on`, `phone`, `emergency_contacts` and `insurances`, and bounds `name` at 255,
  `username` at 64 and `email` at 255, so `divejson validate` refuses a document it accepted
  before if one of those is longer. The UDDF reader takes `born_on` from `<birthdate>`,
  `phone` from the first `<phone>` or else the first `<mobilephone>`, and one insurance per
  `<insurance>`, and an owner recording any of them is a diver even with no name. An
  insurance with no `<name>` is dropped, a phone or an email past its bound is dropped rather
  than cut and an insurer's name is capped at 255, each with a report line. The writer puts
  the same three into `<owner>` in the XSD's order, dates widened to midnight, and reports
  `emergency_contacts` and an insurance's `number`, which UDDF has no element for.

## 0.10.0

- **Breaking: a place is one object, and a dive site carries it.** §6.9 of
  [the specification](https://github.com/divejson/divejson/blob/main/spec/divejson.md) is
  *Location* rather than *Trip Location* and both a trip part and a dive site reference it, so
  `sites[].location` is an object where it was a free-text string and anything reading it as
  text reads `location.name`. Its second text member is `full_name`, the fullest written form
  the source held for the place; `display_name` is removed rather than re-pointed, so a
  document still carrying it is refused as an undefined member rather than read as something
  it no longer means. §3's `south ≤ north` reads on either host now, and a dive site's
  reversed bounding box is reported at `sites/<i>/location/bbox`.

- **The UDDF reader fills a site's locality with its name and nothing else.**
  `<geography>`'s own coordinates are the site's pin and not the locality's centre (§6.10),
  and UDDF has no element for a fuller form of a place or for its extent. The writer spends
  the one `<location>` element each host has the same way it is read — a site's on
  `location.name`, a trip part's on `location.full_name`, the part's own `<name>` already
  holding the name — and reports a site's `full_name`, `position` and `bbox` dropped at
  `sites/<i>/location`, where a note at the site's own path would read as a claim about the
  coordinates the same element just carried.

## 0.9.0

- **Breaking: a trip is a sequence of parts, and records no dates of its own.** §6.8 and the
  new §6.9a of
  [the specification](https://github.com/divejson/divejson/blob/main/spec/divejson.md) replace
  a trip's `locations` with `parts`, each part carrying its own OPTIONAL `starts_on`, `ends_on`
  and nested `location`. A trip's own `starts_on` and `ends_on` are gone, so anything reaching
  into a document for them finds nothing and `divejson validate` refuses either as an undefined
  member; a trip's span is the earliest `starts_on` among its parts and the latest `ends_on`,
  and a trip whose parts carry none has no span. §3's `ends_on ≥ starts_on` reads on a part, so
  that issue is now reported at `trips/<i>/parts/<j>` and a bounding box's at
  `trips/<i>/parts/<j>/location/bbox`.

- **The UDDF reader keeps each `<trippart>`'s own dates and place**, where it returned the
  earliest start, the latest end and a flat list of names. A trip whose parts carry no dates is
  carried rather than dropped, the REQUIRED `starts_on` that forced that being gone; a
  `<trippart>` with a `<geography>` and no `<name>` keeps its dates and loses the place, §6.9
  still requiring a location's name; and one carrying neither a name nor a date produces no part
  at all, which is what lets a trip with no parts come back as one. The writer emits one
  `<trippart>` per part with its own `<dateoftrip>`, omits that element for a part with neither
  date, and writes a part's single date into both of its attributes — both are required there,
  and dropping the element would lose the date the document held.

## 0.8.0

- **Breaking: a course's `agency` is OPTIONAL.** §6.17 of
  [the specification](https://github.com/divejson/divejson/blob/main/spec/divejson.md) leaves
  the member out for a course a private instructor taught, rather than inventing an agency for
  it, so `divejson validate` accepts a course that omits `agency` where the previous release
  refused it, and anything reaching into a document for `course["agency"]` has to reach for it
  as an optional member. A course naming `agency_other` without an `agency` is still invalid.
  A **certification**'s `agency` is untouched and stays REQUIRED.

## 0.7.0

- **Breaking: a dive's number is `number`, and so is a certification's.** §5.2 of
  [the specification](https://github.com/divejson/divejson/blob/main/spec/divejson.md) states
  the rule those two were the only members breaking: a member is never prefixed with the name
  of the object that carries it. The UDDF and `.ssrf` readers set `dive["number"]` and the
  UDDF writer reads it, so anything reaching into a converted document for
  `dive["dive_number"]` finds nothing; `divejson validate` refuses either old spelling as an
  undefined member. A device's `dive_number` is untouched and is now the only one in the
  format, which is what its prefix was always for.

## 0.6.0

- **Breaking: an event's `type` is OPTIONAL and `other` is gone.** §6.6 froze its
  vocabulary at five values with `type` REQUIRED, which made every alarm a computer records
  — a ceiling violation, a fast ascent, a ppO₂ alarm — an `other` carrying a label for the
  life of 1.x. An absent `type` is what `other` meant, so that is the spelling now, and a
  `label` is REQUIRED when the type is absent. Anything reading `event["type"]` has to reach
  for it as an optional member, and an event this package's readers used to emit as
  `{"type": "other", "label": …}` now arrives as `{"label": …}`.

- **A recording says what mode its computer ran in and what decompression model it ran, and
  a profile carries that model's readouts.** The members and their units are §6.4a, §6.4c and
  §6.4 in [the specification](https://github.com/divejson/divejson/blob/main/spec/divejson.md),
  and each format's own mapping document says which of them its files state; none of it is
  enumerated here, a list in two places being a list that disagrees with itself. What is
  worth knowing at this level is that every one of the five readers fills what its files
  carry — UDDF from `<divemode>` and the `<decomodel>` a dive links, FIT from
  `dive_settings`, the Suunto app's JSON from `Header.Diving`, the DM5 XML from `<Mode>` and
  `<PersonalMode>`, and `.ssrf` from nothing, no save file in hand carrying any of it.

- **A Suunto DM5 freedive is a dive.** `<Mode>3</Mode>` was skipped and reported because the
  format had no member for the kind of a dive; §6.4a's `mode` is that member, so the
  recording says `freedive` and the dive is carried. An archive of the reference export
  directory converts to **384** dives where it used to produce 342. `is_a_scuba_dive` is
  gone from that reader; the Suunto app JSON reader's `is_a_dive` stays, because a run and a
  dive really are the same shape there.

- **A Suunto alert carries a §6.6 type as well as the device's wording.** §6.6's vocabulary
  was seeded from that reader's own alert list — one value per distinct meaning, which is
  why two wordings of one occurrence share a value — so "Ceiling Broken" arrives classified
  *and* labelled. An alert outside the table is an event with no type and that wording as
  its label, and two more `Notify` values are carried where the reason for dropping them was
  that the format had nowhere to put them.

- **A negative decompression readout is dropped by the channel's own floor, once for every
  format.** §6.4 floors the new channels at zero, `series.Channel` reads that floor off the
  schema, and a device's absent-marker — a Suunto Ocean's `gf99: -100`, its `NoDecTime: -1`
  — is dropped from the channel and reported once per channel rather than once per sample.
  A value at a device's *display* cap is the opposite case and is carried through: 99
  minutes of no-decompression time is the number the diver read off their wrist.

- **The UDDF writer sends back what UDDF can hold.** The recording's mode goes out as
  `<divemode>` on the first waypoint and the readouts as `<nodecotime>`, `<calculatedpo2>`,
  `<cns>` and `<gradientfactor>` — the last as the documented *fraction*, because this
  writer is not a generator the reader's percent table names. A `gauge` recording,
  `deco_model`, `tts` and `surface_gradient_factor` are each reported `dropped`, the model
  because UDDF's `<decomodel>` requires a tissue table §6.4c has no member for and nothing is
  invented to satisfy a required element. An event whose type UDDF has no keyword for is
  written as its **label**, with the type reported; `docs/uddf-writing.md` has the four cases.

- The vendored `schema/`, `fixtures/` and `docs/` move to a `SPEC_REF` carrying all of the
  above: two new `invalid/` documents — a gradient-factor pair out of order, and an event
  with neither a type nor a label — beside one retired, `other` no longer being a type a
  document can fail on; six new reader pairs; and the mapping documents rewritten around
  what each format now carries.

## 0.5.0

- **Breaking: a dive's `profile` and `source_file` move into `recordings[]`.** A dive now
  carries an array of §6.4a Recordings — one device's record of one dive — and nothing is
  left behind on the dive itself: `dive["profile"]` is gone, and a reader wanting the
  profile a consumer would show takes `dive["recordings"][0]["profile"]`, the first entry
  being the primary. A recording carries at least one of `device`, `profile` and
  `source_files`, which `divejson validate` now checks per recording along with §3 rule 3's
  series integrity and the uniqueness of every stored file's uuid across a dive's
  recordings.

  **Every reader writes one, and a computer worn that sampled nothing is one too.** A
  source that names a device and records no samples yields a device-only recording, because
  a computer on the wrist is a fact about the dive. `.ssrf` is where this shows most: a dive
  may carry a `<divecomputer>` per computer the diver wore, each one a recording in file
  order — while an element that names no computer and kept no sample yields none at all, and
  the dive's own greatest depth, mean depth and water temperature come from the **first**
  element in file order with every later one reported.

- **A recording says what recorded it (§6.4b).** Every reader now fills a `device` — a
  brand, a model, a serial, a firmware version, the name the owner set on the hardware, and
  the device's own dive counter — from fields it previously read and dropped: `.ssrf`'s
  `<divecomputer @model>` and its `Serial` and `FW Version` `<extradata>`, UDDF's
  `<divecomputer>` and the dive's `<internaldivenumber>`, FIT's `file_id` and the
  `device_info` at `device_index` 0, `Device.SerialNumber` and `Header.Diving.NumberInSeries`
  in the Suunto app's JSON, and `<SerialNumber>` and `<DiveNumberInSerie>` in its DM5 XML.
  A device is data on a recording and never a gear item — except in UDDF, which has one
  element for both and where the reader keeps minting the kit item as well.

- **The UDDF writer writes the computer back, folding a kit item and a device into one
  `<divecomputer>`.** The predicate is in `docs/uddf-writing.md`: the dive must link the
  gear item, equal serials settle it either way, and otherwise a device's name-else-model
  has to equal the gear item's name with the brands not disagreeing. A device that folds
  into nothing takes an element of its own, `id="device-<n>"`, with a `<link>` from the dive
  — the one case where reading a written file back returns a gear item the document never
  had. `<serialnumber>` is written for every gear item that carries one and read back into
  §6.12's new `serial`, and the primary recording's counter goes out as the dive's
  `<internaldivenumber>`. UDDF holds one profile per dive, so the primary recording supplies
  the `<samples>` and every other recording is reported dropped with its device kept.

- **Shearwater Cloud Desktop's `Z` is read as no offset.** That application writes the wall
  clock the diver read off their wrist and suffixes it `Z`, so the instant the file appears
  to state is wrong by the diver's own offset. Under a generator table keyed on the exact
  `<generator><name>`, with the manufacturer id checked beside it, a dive's `<datetime>`
  loses that `Z` and the report carries a `resolved` finding. Every other generator is
  unchanged, and `<generator><datetime>` is left alone under this rule and every other.

- The vendored `schema/`, `fixtures/` and `docs/` move to a `SPEC_REF` carrying all of the
  above, along with `docs/writing.md` — the rules a converter follows whatever format it is
  writing, the mirror of `docs/converting.md` — and `docs/uddf-writing.md`, which the
  specification has now adopted.

## 0.4.0

- **Suunto's DM5 XML is the fifth format this package reads.** `divejson convert
  Dive_2021-04-06-1116.xml`, `sniff` answers `"suunto_xml"`, a zip of a whole export
  directory converts as one logbook, and `fixtures/suunto_xml/` carries the pairs any port
  is measured against. A file is claimed on its root element **and** its datacontract
  namespace, where the other XML readers here need only the root: `<uddf>` and `<divelog>`
  are each one format's, and `<dive>` is a name any dive-log format might reach for.

  **The same vendor's two exports disagree about three units**, and only a dive that exists
  in both makes it visible. CNS is whole percent here and a 0-1 fraction in the app's JSON;
  cylinder pressures are millibar against Pascal; and `<SurfacePressure>` is the one
  pressure in *this* file that is not millibar but Pascal — read at the cylinder scale a
  barometer at sea level reports a hundred metres of seawater. Every factor in
  `docs/suunto-xml-mapping.md` is stated beside the JSON reading of the same dive.

  **A `<Mode>3</Mode>` document is a freedive, and is skipped and reported.** DiveJSON has
  no member for the kind of a dive, so a converted freedive would arrive indistinguishable
  from a scuba dive with no gas and no algorithm — mislabelled by omission, in a logbook it
  shares with real scuba dives. It is the answer the app-JSON reader already gives an
  activity that is not a dive.

  **A cylinder with no transmitter writes both its pressures as `0`**, and the pair is the
  format's absent-marker rather than a tank breathed to nothing. §6.3 settles the start
  outright; the end follows it here, because this format never writes one of the two as
  zero on its own. And the sample stream's single unlabelled `<Pressure>` is tied to a
  cylinder by `<TransmitterId>` rather than by counting from the first, which is the same
  answer only until a transmitted deco bottle sits behind an untransmitted back gas.

- The vendored `schema/`, `fixtures/` and `docs/` move to `SPEC_REF` `22690a7`, picking up
  the mapping documents the specification adopted and the general rules it moved into
  `docs/converting.md`: where a fix belongs, the per-channel sample collision, and the
  preserved sub-second fraction.

- **UDDF is the first format this package writes, as well as reads.** `divejson convert
  --to uddf my-logbook.divejson` writes the UDDF beside it, `write_uddf(document)` is the
  same thing from Python, and the report is half the output going out as much as coming in:
  every member UDDF has no room for is named, with a path into the document rather than into
  a file. `registry.WRITTEN` carries `uddf`, and `divejson conform` gains the writer-pair
  comparison it could not run while nothing was registered — a `write/<format>/` pair is a
  document and the file writing it must produce, compared as canonical XML with
  `<generator>` ignored.

  **It is checked through the reader.** Reading a written file back returns the document it
  was written from, on every member `docs/uddf-mapping.md`'s element map carries, and
  `fixtures/write/uddf/` holds the pairs a port is measured against. Every generated document
  is also validated against the UDDF 3.2.2 XSD, now vendored at
  `tests/fixtures/uddf_3.2.2.xsd`, which is the only check that can see element order — and
  most of the types written here are an `xs:sequence`.

  **Nothing is invented to satisfy a required element.** UDDF makes `<greatestdepth>`,
  `<diveduration>` and `<tankpressurebegin>` mandatory where §6 does not, and each takes the
  zero this format's own reader takes back as "not recorded". `<geography>` makes a place
  name mandatory and has no such spelling, so a site with coordinates and no `location`
  loses the coordinates rather than having its name copied into them.
  `docs/uddf-writing.md` is the prose companion, and it marks every place this writer and
  the format's reference writer deliberately disagree.

- Corrects the stale reason behind the Suunto reader's cylinder extremes: the merged sample
  axis reproduces `211.625`, and what loses it is an unmerged one-entry-per-second axis
  (`211.26562`) or the axis's pressure channel in tenths (`211.6`). The rule the docstrings
  guard is unchanged.

## 0.3.0

- **The Suunto app's JSON is the fourth format this package reads.** `divejson convert
  my-dive.json`, `sniff` answers `"suunto_json"`, a zip of them converts as one logbook, and
  `fixtures/suunto_json/` carries the pairs any port is measured against. A file is claimed
  on its shape — an object whose one top-level member is `DeviceLog` — because JSON has no
  magic number and a `.json` suffix says nothing.

  **Its units are SI and §6's are not**: Pascal, cubic metres, Kelvin and a 0-1 gas fraction
  against bar, litres, tenths of a degree Celsius and whole percent, with a 0-1 `CNS`
  beside an `OTU` that needs no conversion at all. Nothing recorded is rounded — a
  transmitter's 21 162 500 Pa is `211.625` bar, to every digit it reported.

  **On the newest export a dive's cylinders are not in the header.** A 2026 Suunto Ocean
  writes no `Header.Diving` block at all; the cylinders are rebuilt from
  `Samples[].DiveEvents.GasSwitch` — the diver's own gas switches — rather than from which
  slots transmitted, because a two-tank dive read off the telemetry comes back as one
  cylinder carrying both pressures, which is the shape a gas-consumption figure is derived
  from.

  **A reading from after the dive ended is not the end pressure.** Bounding the cylinder's
  first and last readings on `Header.DiveTime` moves the answer on every one of the nineteen
  Ocean exports in hand, and on two of them it is the difference between a real end pressure
  and 0.14 bar — the tank once the regulator was purged on the boat. The profile's own
  pressure channel keeps the reading, because it is telemetry the device really recorded.

  This reader computes nothing and settles no scale, so it raises neither an `inferred` nor
  a `resolved` finding. `docs/suunto-json-mapping.md` carries the member map, the three
  header shapes, and what is deliberately unmapped and why.

- **FIT is the third format this package reads, and the first binary one.** `divejson
  convert my-dive.fit`, `sniff` answers `"fit"`, a zip of them converts as one logbook, and
  `fixtures/fit/` carries the pairs any port is measured against. `fitdecode` is a **core**
  dependency rather than an extra, so `pip install divejson` reads FIT with nothing else
  asked for.

  **Its magic is at offset 8**, not at the start of the file, which is why a zip's own first
  bytes can never decide the format of the files inside it — the archive walk sniffs each
  member on its own head, and an application should do the same.

  **A developer field may carry a profile field's name, and the native one wins.** Every
  Suunto session in this project's hand writes a `float32` `max_depth` of 45.90999984741211
  beside the native `uint32`'s exact 45.91; a reader taking the last match by name produces
  a document that validates perfectly and is wrong by a rounding error. Where the developer
  field is the *only* one, the value reads as not recorded and falls through — to Garmin's
  `dive_summary`, and then to the depth samples, where it becomes the first `inferred`
  finding any reader in this package raises and the first entry in a document's
  `extensions.divejson.inferred`.

  `dive_summary`, `tank_summary`, `tank_update` and most of `dive_gas` are Garmin's, no
  Garmin file exists in this project yet, and they are tested over encoder-built messages
  only. `docs/fit-mapping.md` marks every one of those rows **untested** and records what
  is deliberately unmapped and why.

- **Subsurface `.ssrf` is the second format this package reads.** Its save file rather than
  its UDDF export, so it holds everything Subsurface knows: `divejson convert
  my-logbook.ssrf`, `sniff` answers `"ssrf"`, and `fixtures/ssrf/` carries the pairs any
  port is measured against. Every measurement in the format states its unit — `'45.91 m'`,
  `'66:50 min'`, `'12.0 l'`, `'200.0 bar'`, `'22.4 C'`, `'32.0%'` — so one table maps each
  spelling to the number in front of it and **a unit the table does not carry is dropped and
  named** rather than converted by a factor no file has checked. That is also why this
  reader settles no scale and emits no `resolved` finding: the two kinds its report can
  carry are `absent` and `dropped`.

  Reading one Subsurface logbook through both of its export paths gives the same profiles,
  sample for sample, and eight members that differ — the five-star visibility its UDDF
  exporter turns into metres, the air blend and the `0.00` helium that exporter writes for
  a cylinder recording no gas, the `0` kg of lead it writes for a logbook holding no
  weights, the water temperature and the end-of-dive CNS and OTU the export drops, and the
  site `location` it fills with a copy of the site's own name. `docs/ssrf-mapping.md`
  records each, along with what is deliberately not mapped and why.

  **A `.ssrf` dive carries no id**, so its identity is its position in the file and every
  conversion says so. That makes the archive case ordinary rather than exotic: the
  positional stand-in is prefixed by the archive member, so two files' first dives do not
  collide.

- **One entry point for every source format.** `divejson.convert(source)` recognises what a
  file is from its own bytes and reads it through the adapter registered for it;
  `divejson.sniff(head)` answers the same question on a bounded head — `SNIFF_BYTES` of
  them — for an application that has to decide before it has the whole upload, and returns
  `None` for bytes nothing here claims rather than a parse error from whichever reader was
  asked first. `divejson convert --from <format>` says what a file is when the bytes do not.

  **`convert_uddf` and `convert_uddf_file` are gone**, renamed rather than aliased:
  `convert(data)` and `convert(data, format="uddf")` are what replace them, and both
  produce exactly the document `convert_uddf` did.

- **A zip of files in one format is one logbook.** A watch writes one file per dive and an
  account export is an archive of them, so the members are converted together, in
  member-name order, into one document — with every `where` path and every positional
  identity prefixed by the member it came from, so two files whose dives carry no ids do
  not collide. A record two members both define — every per-dive export repeats the site it
  was at — is one record: written once, referred to by both. An archive that mixes formats,
  or holds something nothing reads, is refused rather than partly imported. `max_members`
  and `max_member_size` bound the walk for a caller that needs them, and a member is
  measured before it is opened.

- **A note carries a kind** — `absent` for what the source never recorded, `inferred` for a
  value the converter computed from readings it did, `resolved` for a recorded number whose
  scale the source left ambiguous, `dropped` for what it recorded and this format cannot
  hold. `Conversion.grouped()` groups on the kind as well as the message and returns
  `NoteGroup(kind, message, wheres)`, and `divejson convert` prints the kind beside each
  line. A converter that computes a value lists the member under
  `extensions.divejson.inferred` as well, and those two always travel together; a
  resolution lists nothing, because the number is the source's own. UDDF's `<tankvolume>`
  and `<o2>` scale readings are the `resolved` case, so the list stays absent and nothing a
  UDDF conversion produces has changed.

- **One error base.** Everything a converter raises is a `ConverterError`:
  `UnsupportedSourceError`, `SourceTooLargeError`, `MalformedArchiveError`,
  `DoctypeRefusedError`, `NonConformingOutputError`, and a per-format branch —
  `UddfError`, `MalformedUddfError` — under it. `DoctypeRefusedError` moved off `UddfError`,
  because spec §9 binds every reader rather than the UDDF one.

- **The rules that are not any one format's now live in one place**, so the readers after
  this one inherit them instead of re-deriving them: the `<!DOCTYPE>` refusal and the parse
  target every XML source goes through, the sample axis (ordered by recorded time, one
  reading per second, each channel taking only the samples that carried one, no profile at
  all rather than one of zero length), and which way a source zero reads — asked of the
  member's own schema constraint, so `max_depth` of 0 is absence and `weight` of 0 is a
  diver's "no lead".

- **`divejson conform` walks a corpus by registry id.** A pair directory is checked against
  what this build registers rather than against a table beside the runner, so an adapter
  arrives with its pairs and nothing else has to be told.

## 0.2.0

- **The package moved here**, out of the specification repository. That repository keeps
  what a conformance suite is — the prose, the schema, the fixture pairs and the mapping
  documents — and runs a released implementation against them; every implementation, in
  whatever language, is a repository of its own. One of them living beside the
  specification was an asymmetry every port would have inherited.

- **First release to PyPI**: `pip install divejson`, where the only way to install it
  before was from git. It is 0.2.0 rather than 0.1.0 because 0.1.0 already exists, as the
  package in the specification repository's history — two different trees under one
  version number is worth a number rather than an explanation.

- **`divejson conform <corpus>`**, the conformance runner an implementation of the format
  provides, and what both this repository's CI and the specification repository's run. It
  walks `valid/`, `invalid/`, a directory of reader pairs per source format and
  `write/<format>/` of writer pairs, and separates a case that **failed** (status 1) from
  a corpus whose **shape** stopped cases from running at all (status 2) — an empty
  directory, a pair missing one of its halves, pairs for a format the implementation does
  not register. A suite that read "nothing to run" as success is what that distinction is
  for, and it replaces the hand-kept fixture count that used to guard the same thing.

- **The specification is vendored and pinned.** `SPEC_REF` names the commit that
  `schema/`, `fixtures/` and `docs/` were taken from, and CI checks on every pull request
  that every file the specification owns is byte-identical here and that the pin is an
  ancestor of its `main`. The copy may run ahead — an adapter lands with its own pairs and
  mapping document before the specification adopts them — but it may never contradict.

- **`load_schema()` resolves a schema per minor version**, and a built wheel carries every
  minor the vendored tree has rather than only the one this package validates against.
  Spec §7 gives each minor its own schema, and the directories were already named for
  them.

- **`fitdecode` is a core dependency**, before anything imports it and deliberately not
  behind an extra: `pip install divejson==<release>` has to be the whole install
  everywhere, and a format behind an extra is one every consumer has to know to ask for
  and every runner can quietly skip.

- **`divejson.conform.compared`** is now the package's own rule for what a converted
  document is compared on — everything except `exported_at` and `generator`, which are
  facts about the run rather than about the input. It was a test helper, where a port or
  an application checking its own determinism could not reach it.

- `py.typed`, and an `__all__` on the package naming what it exports.
