# Writing DiveJSON as UDDF

**Non-normative.** The specification is [`spec/divejson.md`](https://github.com/divejson/divejson/blob/main/spec/divejson.md); nothing
here changes what a conforming document is. [`uddf-mapping.md`](uddf-mapping.md) is the
other direction — every element a reader takes into DiveJSON — and this document is what a
writer does with a DiveJSON document that has to become a UDDF file: which member lands in
which element, what UDDF has no room for, and what a reader will make of each thing that
did not fit.

The rules a writer follows whatever format it is writing are in
[`writing.md`](writing.md) — how a writer is checked, the three answers to a required
element the document has nothing for, the report's kinds read on the way out, and a
writer being a function of its input — and the rules that hold in **either** direction are
in [`converting.md`](converting.md), identity among them. Neither is repeated here. This
document carries what is UDDF's, and keeps beside each general rule the example that first
showed it.

## Why write UDDF at all

Because it is what the rest of the world opens. Subsurface, divelogs.de and MacDive read
UDDF, and a diver whose logbook is DiveJSON needs a file they can hand to a dive shop, load
into a desktop application, or upload — the same reason the reading direction exists,
pointed the other way.

DiveJSON's own **reference writer** is the application the format came out of, and it stays
the reference: this is a second writer serving applications that are not that one, not a
replacement for it. The two agree on everything a logbook actually holds, and differ wherever
an application exporting its own data and a converter producing an interchange file want
opposite things. **Each such place is marked "Differs from the reference writer" below**, and
those markers are the list — no count of them is stated anywhere, a figure kept away from the
thing it counts being a second place for it to be wrong.

## What a correct writer is checked against

The three checks are `writing.md`'s. What is UDDF's is how each one lands here.

**The pairs are compared as canonical XML with `<generator>` ignored**, which is this
format's answer to the general question of how two of its files are compared when one was
produced just now: two runs of one writer differ in the version stamped there and in nothing
else. [`fixtures/write/uddf/`](../fixtures/write/uddf) holds them and `divejson conform` runs
them; what each covers is in [`fixtures/README.md`](../fixtures/README.md#writeuddf).

**The self round trip** reads a written file back through a UDDF reader and expects the
document it was written from, on every member [`uddf-mapping.md`](uddf-mapping.md)'s element
map carries. This document is the description of what does not come back.

**It is the only thing that checks a scale both directions agree on.** `divejson conform`
compares a written file with a committed one and never reads it back, so a writer and a
reader that disagree about whether `<gradientfactor>` is percent or a fraction produce two
green corpora and a value a hundred times wrong — see *the gradient factors* below. Every
member this writer scales owes that test in an implementation's own suite, not a fixture.

**`extensions` is the exclusion this direction adds** to the two the corpus already ignores
(`writing.md`), and UDDF is where it is visible: `<generator>` and `/uddf/@version` describe
the file in front of a reader, which after a write is the one this writer produced, so the
source's own generator and declared version stay behind.

**The XSD is the check the corpus cannot make.** UDDF 3.2.2 has one, so validating output
against it belongs in an implementation's own suite — and here it is the only check that can
see element **order**, which is a live hazard in this format: `informationbeforedive`,
`waypoint`, `equipment`, `tankdata` and `trippart` are all `xs:sequence`, so a member added
in the wrong place produces a file a lenient reader — including this format's own, which
takes children by name — is perfectly happy with and no other implementation can open.

## The three answers, in UDDF

`writing.md` states them: write the format's own spelling for "not recorded", or drop the
value and report it, and never invent. UDDF is a clean example of the distinction that
decides between the first two, because it has both shapes as **mandatory** elements.

`<greatestdepth>` is mandatory and its `0` *is* the format's spelling for absence, so it is
written and a reader takes it straight back off. `<geography><location>` is mandatory and a
place name has no such spelling — so a site with coordinates and no `location` loses the
coordinates rather than having its own **name** copied into a member that means something
else. A round trip through that would hand the diver back a location they never wrote.

## The report, going out

`writing.md` has the kinds and what a `where` is. In this format `absent` is an element UDDF
requires that the document had nothing for, and `dropped` is a member UDDF has nowhere to
put — or, in the two findings *Devices* below describes, a fact about the order a dive's
recordings come back in, which the file has nowhere to carry either, in the one *Contacts*
describes, a contact a reader will take for a placeholder, and in the two *People* describes,
a reference with no role that a reader will take for a buddy and a person whose name is
whitespace alone, whom a reader drops; the paths are `dives/0`,
`dives/0/cylinders/1`, `dives/0/people/1`, `trips/0/parts/1`, `contacts/0`, `people/0` and
`$`.

A member with nowhere to go is reported from the record itself and not from a list
(`writing.md`), so **the tables below are a description of what a writer does and not the
source of it** — the next member §6 gains reports itself here rather than going silently.

## The element map

Read `uddf-mapping.md`'s map backwards for everything not called out here — the rows are the
same rows. What follows is only where writing is not simply reading in reverse.

### Document

| DiveJSON | UDDF |
| --- | --- |
| — | `/uddf/@version` — `3.2.2`, the schema written against |
| `generator` | not carried; `/uddf/generator` names **the writer** |
| `exported_at` | `/uddf/generator/datetime` |
| `extensions` | not carried — see above |

`<generator><type>` is `converter`, which is one of the three values `generatorType`
enumerates. The reference writer says `logbook`, being one.

**`<generator><datetime>` is the document's own `exported_at` and never the clock**, which
is where `writing.md`'s function-of-its-input rule lands in this format: the only thing left
moving between two writes of one document is the version stamped beside it, which is exactly
what the pair comparison ignores.

### Identity

Ids are written `<kind>-<uuid>` — `dive-019fec36-b9ec-71c6-a03e-64f59b8b92b1` — because
`xs:ID` is an `NCName` and cannot begin with a digit, which a hex UUID regularly does.
`converting.md`'s identity rule reads a short alphabetic prefix back off, so an id written
this way returns as the UUID it was and a logbook that went out through UDDF comes back with
the identities it left with. The prefixes are `dive`, `site`, `trip`, `gear`, `contact`,
`person`, `diver` and `mfr`. The two elements that stand for another's record rather than
being a record of their own — a part's accommodation, *Contacts* below, and a base's guide,
*People* below — get a numbered id instead.

`<owner id>` is `diver-<uuid>` where the document records anything about the person this
direction maps, and the bare string `owner` otherwise — the latter being what every UDDF
writer in the corpus emits and what a reader is careful never to read as an identity.

### Diver and gear

A document's gear lives inside `<diver><owner><equipment>` and its people beside the owner as
`<buddy>`s, so `<diver>` is written whenever there is an owner to describe — any member the
table below maps, `uuid` aside — **or** a piece of kit to hang on one, **or** a person to
write beside it. A diver recording only what UDDF has no element for, such as
`emergency_contacts`, in a document with no gear and no people, therefore gets no `<diver>`,
and the report says so.

| DiveJSON | UDDF |
| --- | --- |
| `name` | `personal/firstname` + `lastname`, split as below |
| `email` | `contact/email` |
| `phone` | `contact/phone` |
| `born_on` | `personal/birthdate/datetime` |
| `insurances[]` | `diveinsurances/insurance`, one per element, in document order |
| `insurances[].provider` | `diveinsurances/insurance/name` |
| `insurances[].expires_on` | `diveinsurances/insurance/validdate/datetime` |

`personalType` requires a first and last name where DiveJSON holds one string: the first
whitespace-separated token becomes the given name and the remainder the family name, and a
one-token name leaves `<lastname>` **empty** rather than repeating the given name. A reader
joins them back with a space, so any split survives. A diver with no `name` gets both
elements empty, `personalType` requiring them whatever else the owner carries; they are
valid `xs:string`s, which a reader takes as a nameless diver beside anything else the table
maps and as no diver at all beside nothing but a kit list.

**The owner's children run in the XSD's order**, which a reader taking children by name
never checks. `<owner>`'s type extends the one UDDF gives every person, so they run
`personal`, `address`, `contact`, then `equipment`, `medical`, `education`,
`divepermissions`, `diveinsurances`, `notes`: a `<contact>` sits between `<personal>` and
`<equipment>`, and `<diveinsurances>` after the kit list. Inside `<contact>`, `<phone>`
comes before `<email>`, `contactType` being a sequence. `personalType` is an `xs:all`, so
`<birthdate>` may sit anywhere among the names.

**A date goes out widened to midnight, `YYYY-MM-DDT00:00:00`.** `<birthdate>` and
`<validdate>` are `encapsulatedDateTimeType`, whose one child `<datetime>` is an
`xs:dateTime`, and a bare date fails the XSD — though UDDF's own documentation writes one in
its examples. It is `<dateoftrip>`'s answer (*Sites and trips* below) and it invents nothing:
the member is a date, so a reader takes the date back off the front and the midnight never
reaches a document.

An insurance's `number` and the diver's `emergency_contacts` and `portrait_file` have no
element, and each is reported — *What is never written* has why.

Gear types land in `equipmentType`'s elements. A type UDDF names only by its broader kind
goes to that kind's element: a `wing` is a buoyancy control device, so it is written as
**`<buoyancycontroldevice>`**, which a reader maps back to `bcd`, §6.12's general word for
one. A type UDDF's own vocabulary does not name at all goes to **`<variouspieces>`**, its
catch-all, which a reader maps back to `other`; that is the same translation a reader makes
for `<lead>` in the other direction. Either way the type did not survive, and it is
reported.

| `gear.type` | UDDF element | comes back as |
| --- | --- | --- |
| `mask`, `fins`, `gloves`, `boots`, `compass`, `knife`, `light`, `regulator`, `rebreather`, `scooter` | the same name | itself |
| `bcd` | `buoyancycontroldevice` | itself |
| `wing` | `buoyancycontroldevice` | `bcd` |
| `computer` | `divecomputer` | itself |
| `cylinder` | `tank` | itself |
| `wetsuit`, `drysuit` | `suit`, with `<suittype>` | itself |
| `other` | `variouspieces` | itself |
| `snorkel`, `vest`, `undergarment`, `hood`, `tech_shorts`, `smb`, `mirror`, `whistle`, `reel`, `slate`, `camera`, `line_cutter`, `shears`, `transmitter`, `backplate` | `variouspieces` | `other` |

`camera` is in the last row for a schema reason rather than a vocabulary one: `cameraType`
extends `ID_TYPE` rather than `namedType`, so a `<camera>` has no `<name>` at all and could
carry only a nameless body-and-lens breakdown.

**A gear item's `serial` (§6.12) is written to `<serialnumber>`**, on whatever element its
type produced. `equipmentPieceType` carries that element for every piece rather than only
for a computer, which is the same breadth §6.12 gives the member, so a serialled regulator
keeps its serial through a round trip like any other piece. On a `computer` it does more
than travel: it is what the fold below tests before any name, and it is what a folded
element hands back to the gear item on the way in ([`uddf-mapping.md`](uddf-mapping.md)),
which is what closes that round trip rather than merely surviving it.

**A vessel's facts go out on its `<tank>`** (§6.12): `material` as `<tankmaterial>` and then
`volume` as `<tankvolume>`, in cubic metres, after the piece's `<notes>` — `tankType` adds the
two to `equipmentPieceType` in that order. No other element has either child, so on an item
written as anything but a `<tank>` the two are reported, as `working_pressure` and
`dive_time` are on every element.

**Differs from the reference writer**: it sends `line_cutter` and `shears` to `<knife>`, on
the grounds that they are cutting tools and that scattering a diver's cutting tools into the
catch-all beside the SMB reads worse. A converter does not, because `<knife>` asserts a
knife where `<variouspieces>` asserts nothing — losing a type honestly beats substituting a
near one, and the report is what makes the loss visible either way. An element naming the
type's broader kind is not a near one: `<buoyancycontroldevice>` says nothing of a wing that
is not true of it, which is why a wing goes there rather than to the catch-all. The same rule
keeps an `undergarment` and `tech_shorts` out of `<suit>`, though its `<suittype>` of `other`
looks like room for either: a reader brings back every `<suit>` that is not a dry one as a
`wetsuit` ([`uddf-mapping.md`](uddf-mapping.md)), a near type substituted for the true one.

**`equipmentType` is an `xs:sequence`, so a logbook's gear comes back grouped by type**
rather than in the order the document listed it. Nothing is lost by that — every piece keeps
its uuid — so it carries no finding.

### Devices, and the one element they share with gear

UDDF's `<divecomputer>` is a piece of kit *and* the hardware that recorded a dive
(`uddf-mapping.md` reads it both ways), and this direction has to put both into one
element wherever it can: **one `<divecomputer>` per computer**, not one per gear item
plus one per recording. Writing the same computer twice would put two kit items in a
reader's gear list where the diver owns one, and give one machine two `xs:ID`s. The fold
below is how the two are recognised as one — and its first leg is the only thing that can
still cost a computer a second element, for a reason set out below.

**When two are one computer.** The devices go first: they fold with each other before any
gear item is considered, so that one computer's every recording is a single **device
record**. That record is what the legs below test, and testing the record rather than each
recording's device separately is what keeps the cardinality rule at the end of the list from
reading one computer's nine other dives as nine ties.

Between a gear item `G` whose `type` is `"computer"` and a device record `D`, with every
string trimmed and case-folded and `label_D` being `D.name` else `D.model`:

- **The dive must link the gear item**, and this leg is asked per **recording** rather than
  per computer. A folded element reaches a dive only through the `<equipmentused><link>` the
  dive's own `gear_uuids` produced, so a recording whose dive does not list `G` does **not**
  fold, whatever the legs below would say, and its device takes an element of its own. Where
  `D` covers several recordings and only some of their dives link `G`, `D` splits along that
  line: those recordings fold and the rest do not. This leg asks whether folding is open at
  all; the ones below ask which gear item a linked `D` folds into.
- **Both carry a serial** — §6.12's and §6.4b's — → fold **iff** the two serials are equal.
  **Serials that differ mean different computers, and there is no fall-through to the
  label.** Without that leg, two Suunto Oceans each plausibly named `Suunto Ocean` with
  brand `Suunto` fold on the label and one machine's serial goes out on the other's element.
- **Otherwise** → fold iff `label_D` is present, `G.name` equals it, and the brands do not
  disagree — `G.brand` against `D.brand`, an absent brand on either side disagreeing with
  nothing.
- **`label_D` absent** → **no fold**, whatever else matches. A device carrying only a brand
  matches nothing.
- The **same predicate folds two devices**, `label` being `name` else `model` on each side.
  This is the step above stated as the rule it is, and it is the one leg the link plays no
  part in: two devices have no gear item between them, so the first leg has nothing to ask
  of them and a computer's recordings group whatever their dives link. That is where the
  serial leg does its real work: one computer recording ten dives is ten recordings and one
  device record.
- **At most one gear item per device record and one device record per gear item.** On a tie,
  the first in document order wins and the rest are reported — a fold is not a merge, and
  silently picking one of three would put a serial on an element the diver never meant. A
  tie here is two *different* computers claiming one kit item, the losing one keeping an
  element of its own.

**This is deliberately not symmetric about absence, and the asymmetry is worth stating
because the neighbouring comparison is.** Asking whether two *files* are records of one
computer, an absent member on either side means "this format has no such field" rather than
a mismatch — calling it one there would split one computer's recordings across two records.
The fold is not that comparison. One side is a user's own record whose `name` is REQUIRED
(§6.12) and the other is a file reading that is routinely one member wide, so carrying the
symmetric rule across would make a bare device match every computer the diver owns. Hence
the `label_D`-absent leg above: absence on the device's side is a refusal to guess, not a
match.

What a folded element carries, in `equipmentPieceType`'s own sequence — `<name>`,
`<manufacturer>`, `<model>`, `<serialnumber>`, `<notes>`, which is an `xs:sequence` and not
a free order:

| DiveJSON | UDDF |
| --- | --- |
| the gear item's `name`, else the device's `name` | `<name>` — mandatory, exactly one; **empty** where neither side carries one |
| the gear item's `brand`, else the device's `brand` | `<manufacturer><name>` |
| `recordings[].device.model` | `<model>` |
| the device's `serial`, else the gear item's | `<serialnumber>` — where both carry one the fold has already made them equal |
| `recordings[].device.dive_number` | the dive's `<internaldivenumber>` |

**The `<name>` row stops at the device's `name` and does not fall through to its `model`**,
which is what makes the element of a device that did not fold round-trip. `<name>` is
mandatory on the element, so a device on an element of its own with no `name` of its own —
there being no gear item beside it to supply one — gets an **empty** one: a valid
`xs:string` that the reading direction takes as no name at all, so it comes back as no
`device.name` (§6.4b forbids an empty member) and, because §6.12 makes a gear item's `name`
REQUIRED, as no gear item either. Writing the model there instead would hand a reader back
two things the document never had: a `device.name` and a kit item, both spelled `Perdix 2`.

`<internaldivenumber>` sits on the dive rather than on the element, between `<divenumber>`
and `<datetime>` in `informationbeforediveType`'s sequence, and it is an
`xs:positiveInteger` where §6.4b puts a floor of 0 under the counter — so a device counter
of `0` is **not written**, and is reported, the same trade `<divenumber>` already makes: a
zero there invalidates the whole document rather than one element.

**A device that does not fold gets an element of its own, and that element reads back
as a gear item — where the device carries a name.** Three things send a device here: no gear
item matches it; one does and its recording's dive does not link it, which is the first leg
above; or one does and the cardinality rule awarded that gear item to a different device
record, the tie's loser being reported and left with an element of its own. This is
the one place a written file returns *more* than it was written from, and it is the only
documented exception to `writing.md`'s self round trip, which is otherwise a rule about what
does not come back. A **nameless** such device is outside the exception rather than a second
one: its element carries the empty `<name>` above, the reading direction drops a nameless
piece, and nothing comes back that did not go out. A logbook whose dives were imported from
files but whose owner never listed the computer in their kit is the ordinary case, so the
alternative — writing no element — would lose the device from every such file, and the
device is why this member exists. The element is `<divecomputer id="device-<n>">`, numbered
from 0 over the document's recordings in order, with `<manufacturer id="mfr-device-<n>">`
beside it: a deliberately **non-UUID** id, so that `converting.md`'s identity rule mints the
returning gear item a derived uuid of its own rather than reading a real one back off it —
an id built from a dive's uuid would come back as a gear item wearing that dive's identity,
which §5.3 forbids outright. The dive's `<equipmentused>` gains a `<link>` to it, after the
links its `gear_uuids` produced.

**A folded device reaches a dive only through its gear item's link, which is why the fold
has a first leg at all.** The element is the gear item's, so a dive whose `gear_uuids` does
not list that item carries no link to the computer that recorded it — and a document may
perfectly well say a recording's device was `D` while leaving the matching kit item off that
dive's list. Folding there would drop the device from the file: nothing on the dive would
point at the element holding it, and a reader would hand that dive back with no device at
all. So that recording does not fold, and its device takes the `device-<n>` element above,
which needs no gear link. Both facts then survive — which computer recorded the dive, and
which gear the diver recorded using — and since nothing is lost, nothing is reported.

**Linking the gear item anyway** would be the tidier file and a worse one: `<equipmentused>`
is what the diver wore, and a writer adding a piece to it would be answering a question about
the dive that the document answered differently. Coming back in, it would also credit that
item with a dive it was never worn on, inflating a `dive_count` the diver never recorded.

**The price is a computer that appears twice**, and a document pays it whenever a `computer`
gear item it carries is matched by a device whose dive does not link that item. That takes in
the ordinary shape where **no** dive links any gear at all — a logbook keeping its kit list
at the owner's level rather than per dive — as much as the mixed one: the gear item goes into
`<equipment>` whatever the dives say, and the recordings that could not fold into it take a
`device-<n>` element beside it, so two elements describe one machine and a reader takes the
second as a second kit item, under the exception above. Where some dives link the item and
others do not, both elements are in use at once, the linked dives reading their device off
the gear item's element and the rest off the `device-<n>` one. This is the one thing the
*one `<divecomputer>` per computer* rule this section opens with does not hold for. A
duplicate in a kit list is visible to the diver and correctable in a moment; a device that
never arrived is neither, which is what makes this the cheaper of the two.

**The links come back in the kit list's order rather than the recordings'**, and where the
two disagree the dive loses something on the way in. A reader recovers a dive's recordings
from its `<equipmentused>` links and gives the dive's two once-per-dive facts — its
`<samples>` and its `<internaldivenumber>` — to the **first** `<divecomputer>` linked, there
being nothing else in the file to give them to
([`uddf-mapping.md`](uddf-mapping.md), which also says a reader must not read primacy into
that order). The links themselves are the dive's `gear_uuids` in the diver's own order, with
the `device-<n>` elements appended after them. So the sequence is a fact about the gear list
and not about the recordings, and the two agree only by construction. Rewriting them is not
open: `<equipmentused>` is the diver's own list and its order is a member of the document, so
a disagreement is a loss to name rather than a file to rearrange.

Two shapes, each reported against the dive:

- **A `computer` gear item the dive links that no recording's device matches takes the first
  link**, so the profile and the device counter come back on *that* computer rather than on
  the one that recorded the dive. The ordinary case is a diver whose kit list still holds an
  old computer, listed on a dive some other machine recorded.
- **A dive's own computers reached in another order** — its kit list running through them
  differently, or one of its devices folding into nothing and taking a `device-<n>` element
  appended behind the rest — so its recordings come back reordered. §6.4a makes that a fact
  about the document rather than a presentation detail: a recording has no uuid (§5.3), so
  its position is the only thing that says it is the primary.

**Neither has a pair**, every writer pair with a dive putting the primary's element first, so
both are written down here rather than left to the first writer to meet one — the same answer
the link leg's refusal gets in [`fixtures/README.md`](../fixtures/README.md#writeuddf).

**What is *gained* is not reported, which is the same rule read the other way.** A linked
computer no recording answers to, anywhere but that first link, comes back as a recording the
document never had — exactly as it comes back as a gear item the document never had, which is
the documented exception above. Nothing is lost, so nothing is said. That covers the most
ordinary two-computer logbook there is, and the hand-logged dive with no recordings at all in
a logbook whose owner listed their computer in their kit.

**`device.firmware` has no slot**, `equipmentPieceType` carrying no such element, and is
reported once per device that has one. So is a recording's **`source_files`**: §6.7 is
metadata about bytes UDDF has nowhere to reference, which is the same answer the dive-level
member got before it moved.

**A recording's `started_at` has no slot either**, and this is the one worth being careful
about. UDDF gives a dive one `<datetime>` and one `<samples>`, so a document whose dive
carries more than one recording cannot be written whole: the **primary** recording — the
first, §6.4a — supplies the `<samples>`, and every other recording is reported as dropped,
with its device still folded into `<equipment>` so that what was worn is not lost along with
what it sampled. Where the primary recording states its own `started_at`, `<datetime>`
remains the **dive's**: §6.2's `started_at` is the logbook's and is what every reader of a
UDDF file expects to find there.

### Sites and trips

`geographyType` makes `<location>` mandatory, so **coordinates and an altitude are written
only where the record has a place name**: a site with a `position` or an `altitude` and no
`location` keeps its name and loses them, reported.

**Differs from the reference writer**: it puts the site's own **name** in `<location>` and
keeps the coordinates, which is defensible for an application exporting data it holds a name
for and wrong for a converter — a round trip through it hands the diver back a `location`
they never wrote. This is the same trade *The three answers* describes, and it is the one
place in the document where the reference writer takes the third of them.

A site's `other_names` go out as its `<aliasname>`s, in order, after its `<name>`, and its
`altitude` as `<geography>`'s `<altitude>` beside its pin. Its `depth_from` and `depth_to`
go out as `<sitedata>`'s `<minimumdepth>` and `<maximumdepth>`, the deep end first because
`sitedataType` is an `xs:sequence` that lists it first; `<sitedata>` follows `<geography>`
and precedes `<notes>`, as `siteType` orders them.

A site's `external_ids`, `water_type`, `entry_types` and `tags` have no slot, and each is
reported `dropped`. UDDF's site has no identifier from outside the file, no entry and no tag,
and its `<environment>` and `<density>` class the water body and weigh the water rather than
name its kind: writing `salt` as a density would invent the number, and as `ocean-sea` would
say something about the place the document does not.

A trip becomes one `<trippart>` **per §6.9a part**, which is as close to an identity as
this document gets: both formats model a trip as a sequence of stretches, each carrying its
own dates and its own place, so a part goes out whole instead of having its dates lifted to
the trip. A part's `location.name` is both its `<name>` and its `<geography><location>`, its
own dates the `<dateoftrip>`, and its `accommodation_uuid` an `<accomodation>` — *Contacts*
below. The name goes in both slots: `<name>` is mandatory, `<location>` is the slot a reader
takes the place from ([`uddf-mapping.md`](uddf-mapping.md)), and with the same text in each a
reader has no differing label to report. `<location>` is also what lets `<geography>` carry
coordinates at all, and a location's `name` is REQUIRED, so **every part whose location has a
`position` is written with its coordinates**.

**A trip with no parts still needs one `<trippart>`** — `tripType` requires at least one —
and gets a nameless, dateless one, an empty `<name>` being a valid `xs:string` that reads
back as no part rather than as an empty one. Nothing is reported for it: the document held
no part, and no part is what comes back.

**A part with no `location` gets that same empty `<name>`, and it is reported `absent`**,
`simpleNamedType` making `<name>` mandatory where the part has nothing for it. The finding
says what a reader will take the placeholder as, and that turns on what else the part is
written with: one given dates or a copy of where the diver stayed (*Contacts* below) comes
back as the placeless part it was, and one given **none** of a place, a date and a copy does
not come back at all, being indistinguishable from the floor above. That second case is the
one shape of written part the self round trip loses, and naming it in the report is what
`writing.md` asks of a loss.

The trip's **note** goes on the first `<trippart>` and nowhere else, since a reader joins
every part's notes: writing it on each would hand back a note repeated once per part. A
part carries no note of its own (§6.9a), so nothing is displaced by it.

`<dateoftrip>`'s `startdate` and `enddate` are both `use="required"` and both `xs:dateTime`
where DiveJSON holds plain dates, so each is widened to midnight and a reader takes the date
back off the front. The rules below are **per part**, where they were per trip while a trip
held the dates:

- A part with **neither** date gets **no `<dateoftrip>`** at all, the element being
  `minOccurs="0"`. Nothing is lost and nothing is reported.
- A part with **one** of the two has nothing for the other attribute, so **the date it has
  is written into both** and the finding says so: a reader sees a stretch that began and
  ended on one day. UDDF has no spelling for an open one, and the alternative — dropping
  the element — would lose the date the source did record.

`trips[].parts[].location.bbox` has no UDDF slot at all.

**A dive site's locality loses two members where a part's loses one**, and the reason is the
element it has to share. A site's `<name>` is the site's own, so the locality has only
`<geography><location>` to live in and that one slot takes `location.name` — which leaves
`sites[].location.position` and `sites[].location.bbox` with nowhere to go, `<geography>`'s
own `<latitude>` and `<longitude>` being the **site's** pin and not the locality's. Both are
reported dropped. A part's `<geography>` is its location's own, so it loses only its box,
which is the asymmetry [`uddf-mapping.md`](uddf-mapping.md) describes from the reading side.

### Contacts

A contact goes out as **one element of its own**, and its roles choose which:

| DiveJSON | UDDF |
| --- | --- |
| a contact whose `roles` are exactly `["shop"]` | `<business><shop id="contact-<uuid>">` |
| every other contact | `<divesite><divebase id="contact-<uuid>">`, before the `<site>`s |
| `name`, `notes` | `<name>`, `<notes><para>` |
| `address` | `<address>`, `region` as `<province>` |
| `phone`, `email`, `links` | one `<contact>` holding `<phone>`, `<email>` and a `<homepage>` per link, whichever are present, in that order, the links in list order |
| `dives[].contact_uuid` | `<informationbeforedive><link ref="contact-<uuid>">`, after the dive's site links |
| `trips[].parts[].accommodation_uuid` | an `<accomodation id="accommodation-<n>">` copy of the contact inside the part, and the part's `type` |

**A link goes out as its `url` alone.** `<homepage>` is an `xs:anyURI` repeated as often as
needed and `contactType` has no element beside it, so each link is one `<homepage>` and a
reader brings the list back in order, while every `label` is reported `dropped`. A part's
`<accomodation>` copy carries the same `<homepage>`s, being a copy of the whole `<contact>`.

**`<shop>` is the one slot that says its role back**, so a contact that is a shop and nothing
else takes it. Every other contact — a dive center, a school, a hotel, a club, one recording
no role at all — goes to `<divebase>`, the only other slot that holds an `<address>`, a
`<contact>` and `<notes>` and that anything may link to. `<divesite>` is an `xs:sequence` of
bases and then sites, so the bases come first; `<business>` goes before `<diver>` by choice,
the root being an `xs:all`. `addressType` requires its `<country>` as §6.19 does, so an
address goes out whole.

**`roles` is not written**, UDDF having no element for one — but the slots a contact goes out
in imply roles on the way back: `dive_center` for a `<divebase>`, `shop` for a `<shop>`,
`accommodation` for each `<accomodation>` copy. Where the roles those imply are not exactly
the contact's own, `roles` is reported `dropped`. That includes a contact recording none,
which comes back a `dive_center`, the one slot open to it.

**A dive's link to its contact goes after its site links**, and its people's after that
(*People* below). UDDF's prose names buddies and sites as the targets of this `<link>` and
its XSD takes any id, so the link is schema-valid and a reader resolves it
([`uddf-mapping.md`](uddf-mapping.md)). After rather than beside: an importer reading one
link takes the first as the dive's site, which is why the primary site leads, and a contact
ahead of it would be read as the site.

**A part's accommodation is a copy.** `trippartType` holds an `<accomodation>` inside the
part rather than linking to one, so each part gets its own copy of the contact — `<name>`,
`<address>`, `<contact>` and `<notes>` — spelled as the XSD spells it, with one m. Its `id` is
`accommodation-<n>`, numbered from 0 over the copies in document order: document-unique, as
`xs:ID` requires, and not the contact's `contact-<uuid>`, which its base already holds. A
reader folds each copy back into the base by name, so two parts staying at one contact come
back as one. The part's `type` is `boat` where the contact's roles include `liveaboard` and
`hotel` otherwise, and a part with no accommodation gets none. A liveaboard goes out this way
too rather than as UDDF's `<operator>` with a `<vessel>`: the vessel is mandatory beside the
operator, and §6.18 has no boat to put in it.

**A part whose accommodation shares its name with another contact gets no copy.** A reader has
nothing but the name to fold a copy by, so where two contacts in the document have one name —
trimmed and case-insensitively, a chain's two branches — a copy of either comes back as
whichever the reader meets first, and hands that one whatever of the other's it lacks. Such a
part is written with no `<accomodation>` and no `type`, and its `accommodation_uuid` is
reported `dropped`: a part that comes back without its accommodation is a loss the report names,
where one pointing at the other branch is a wrong answer nothing would.

**A name-only `<divebase>` nothing in the file points at does not come back.** A contact with
nothing to write but its name — no address, phone, email, links or notes, its roles,
position, `external_ids` and `created_at` having no slot — goes out as exactly the shape
[`uddf-mapping.md`](uddf-mapping.md) skips as a placeholder wherever no dive links it and no
`<accomodation>` copy carries its name, and there it is reported `dropped`. The ordinary case
is a school only a course or a card names, those records having no slot at all; the other is
a contact only parts stay at, whose copies the rule above withholds. Everything else comes
back: every contact a dive links or a copy names and every shop, with its name, phone, email,
links, address and notes, and its roles as its slots imply them — and every part's
accommodation but the ones the rule above reports.

### People

| DiveJSON | UDDF |
| --- | --- |
| a person | `<diver><buddy id="person-<uuid>">`, after the `<owner>`, one per person in document order |
| `name` | `personal/firstname` + `lastname`, split as below |
| `phone`, `email`, `links` | one `<contact>` holding `<phone>`, `<email>` and a `<homepage>` per link, whichever are present, in that order, each `label` reported as a contact's is (*Contacts* above) |
| `notes` | `<notes><para>` |
| a dive's reference with the role `buddy`, or with none | `<informationbeforedive><link ref="person-<uuid>">` |
| a dive's reference with the role `guide`, on a dive whose contact goes out as a `<divebase>` | a `<guide id="guide-<n>">` under that base linking the person's `<buddy>`, and a `<link>` from the dive to the guide |

**Every person goes out, whatever references them.** The `<buddy>` elements are the
logbook's people rather than any one dive's, so a person only a trip or a course names is
written too, and comes back as a person nothing references. A document with no owner to
describe still gets its `<owner>`, which `<diver>` requires ahead of any `<buddy>`, as the
bare `owner` with the empty names *Diver and gear* describes: a reader takes that as no diver
at all.

**A name is split at its first space.** `<firstname>` takes the first word and `<lastname>`
the rest, and a one-word name leaves `<lastname>` empty, `personalType` requiring it. A reader
joins the non-empty parts with single spaces ([`uddf-mapping.md`](uddf-mapping.md)), so a
name whose words are separated by single spaces, with none around them, comes back
byte-identical. Any other whitespace in a name goes out normalised to that and is reported,
and a name of whitespace alone goes out empty, which a reader drops along with every
reference to the person, and is reported too. The first space is where Subsurface's and
Bubbletrail's UDDF exports split a name, so a reader of either that re-joins the two
elements sees the same string. A buddy's children run in
`personType`'s order: `<personal>`, `<contact>`, `<notes>`.

**A dive's people are linked in the dive's own order, after its sites and its contact**
(*Contacts* above), each reference one `<link>`.

**`buddy` and no role at all are one plain link**, and a plain link reads back as `buddy`,
which is UDDF's own reading of a dive linking a buddy directly. So a reference with no role
comes back with one the document never had, and it is reported, as a contact recording no
roles is (*Contacts* above): an absent role says only that the person was there, and `buddy`
says they dived alongside the diver, which a companion who stayed on the boat did not.

**`guide` is the one other role UDDF can say, and only through a dive base.** `<guide>` is a
child of `<divebase>`, holding nothing but an id and a `<link>` to a buddy, so a guide
reference on a dive whose contact goes out as a `<divebase>` becomes a `<guide>` under that
base, and the dive links the guide where it would have linked the buddy. A base carries one
`<guide>` per person, however many of its dives that person led, numbered from 0 over the
document's guides in the order they are first needed. On a dive whose contact is a `<shop>`,
or which has none, there is no base to hang a guide on: the reference is a plain link and
its role is reported.

**Every other role is reported, and its reference still goes out as a plain link**, which
reads back as `buddy`: `instructor`, `student` and `companion` have no UDDF spelling on a
dive. `<student/>` is not one for `student` — it is a flag on the buddy, saying the person
is the owner's student on every dive that links them, where a role is one dive's.

**A trip's people and a course's are not written**, `<trippart>` linking only a dive base and
UDDF having no course, and each is reported; a certification's `instructor_uuid` goes with
the certification (*What is never written*). A person's `created_at` and `extensions` have no
slot, as a contact's do not.

### Dives

`<divenumber>` is an `xs:positiveInteger` where §6.2 puts no floor under `number`, so a
dive numbered 0 or below is written **without** one and reported. A zero there would make
the whole document invalid, which is a file nobody can open rather than a dive nobody can
number.

`<greatestdepth>` and `<diveduration>` are both mandatory where `max_depth` and
`submerged_time` are optional. Both take **`0`**, reported: the schema excludes zero from
each of those members, so a reader takes the zero back as "not recorded" rather than as the
surface or as a dive of no length.

`informationbeforediveType` is an `xs:sequence`: `<link>`s first, then `<divenumber>`,
`<internaldivenumber>`, `<datetime>`, `<airtemperature>`, `<altitude>`, `<equipmentused>`,
`<apparatus>`, `<platform>`, `<tripmembership>`, `<surfacepressure>`. Among the links the
sites lead, the contact follows (*Contacts* above) and the people come last (*People* above)
— a link to a base or a shop being one UDDF's prose does not list and its XSD allows.
`informationafterdiveType` is an `xs:all` and its order is free; this writer follows the
order the type declares, which puts `<current>` after `<visibility>` and `<rating>` after
`<notes>`.

**`rating` is doubled** onto `<ratingvalue>`'s ten steps, and reads back as itself, half of
an even number needing no rounding. `current` goes out on `uddf-mapping.md`'s table read
backwards, `light` as `mild-current`, so `very-mild-current` is never written.

**`type` and `entry_type` land in `<apparatus>` and `<platform>`, and neither vocabulary
fits.** A value that does not come back as itself is reported, as a gear type is (*Diver
and gear* above):

| `type` | `<apparatus>` | comes back as |
| --- | --- | --- |
| `open_circuit` | `open-scuba` | itself |
| `closed_circuit` | `rebreather` | itself |
| `semi_closed` | `rebreather`, reported | `closed_circuit` |
| `surface_supplied` | `surface-supplied` | itself |
| `freedive`, `snorkel` | nothing, reported | absent |

| `entry_type` | `<platform>` | comes back as |
| --- | --- | --- |
| `shore` | `beach-shore` | itself |
| `pier` | `pier` | itself |
| `boat`, `pool` | nothing, reported | absent |

`<apparatus>` has no `other` to send a freedive or a snorkel to. UDDF's boats are a small
boat, a charter boat, a live-aboard and a barge, and a plain `boat` written as any of them
would describe a boat the diver never did, so none is written; a pool has no platform at all.

`started_at` is written **exactly as recorded**, offset and sub-second fraction and all;
§5.2's rule that an offset is never supplied applies as much to a writer as to a reader.

**A `started_at` that is a date goes out as the bare date**, `<datetime>2002-06-18</datetime>`,
and nothing is reported. UDDF disagrees with itself about that spelling: its documentation
says lower-order time and date elements may be omitted, while its XSD types `<datetime>`
`xs:dateTime`, which a bare date fails. This writer takes the documentation's side, because
both alternatives lose something the file could have kept. Midnight with a report line would
be a time the document never had — a reader cannot tell it from a dive that began at midnight,
so the round trip returns one — and dropping the dive would take a whole dive out of the file
a diver hands to a shop. `uddf-mapping.md` reads the bare date back as the date-only start it
was. A date **member** is another matter, and *Diver and gear* widens those to midnight: a
`born_on` is a date whatever the file says, so a reader takes the date off the front and
the midnight never reaches a document, where a dive's start could have been a time.

The XSD assertion an implementation keeps for its output therefore widens a bare dive
`<datetime>` for that pass alone. The pass exists to catch element order and a mandatory
child left out, and a date's spelling is neither; exempting the element rather than the
spelling would blind it to both. A consumer that validates against the XSD refuses the file,
which is the price of this answer, and no consumer's handling of a bare `<datetime>` has
been checked.

`recordings[].surface_pressure` is written from the **primary** recording, to the dive's
`<surfacepressure>` — UDDF states one per dive, and a later recording's goes with that
recording under *What is never written*.

Members with no UDDF slot anywhere: `water_type`, `tags`, `waves`, `weather`, `boat_name`,
`entry_position`, `exit_position`, `course_uuid`, `created_at`, and — on the recording rather
than the dive —
`recordings[].salinity`, `recordings[].cns_start`, `cns_end`, `otu_start` and `otu_end`,
`recordings[].source_files`, `recordings[].started_at` and
**`recordings[].device.firmware`**, `equipmentPieceType` carrying no firmware element, so a
`dropped` finding reports it on every export whose device has one. *Devices* above has the
reasoning for the last three. UDDF's per-waypoint `<cns>` is a channel and not the clock's
two ends, and its one density element sits on a recalculated profile rather than on the dive
(`uddf-mapping.md`, *Deliberately not mapped*), so neither is a home for these.

A dive's `sightings` are not on that list: `<informationafterdive><observations>` is their
slot. They are not written even so, and *What is never written* says why.

### Cylinders and gases

`<tankpressurebegin>` is mandatory where `start_pressure` is optional, and takes **`0`** —
which §6.3 names as the absent-marker devices write and a reader reads back as not
recorded. The cylinder therefore keeps its size and its gas.

**Differs from the reference writer**: it omits the whole `<tankdata>` for a cylinder with
no start pressure, having a `logbook.divejson` beside the export to keep the cylinder in. A
converter has no such second file.

**A cylinder gets a `<mix>` of its own within its dive.** Gases deduplicate across the
logbook — a hundred air dives share one `<mix>` — but two cylinders of *one* dive never
share, even carrying an identical blend. `<tankpressure ref>` and `<switchmix ref>` address
a **mix** rather than a cylinder, and a reader resolves a shared reference positionally, so
a sidemount pair on one blend would come back with its two pressure channels crossed the
moment one of them missed a waypoint the other had.

A cylinder whose gas the document never recorded still gets a `<mix>`, carrying a `<name>`
of `unrecorded` and no `<o2>` at all — which is how UDDF says nothing about a gas, and what
gives that cylinder's pressure channel something valid to point at. "No mix recorded" and
"air" are different gases and one `<mix>` cannot be both.

`<mix>` fractions are 0–1 where §6.3 holds percentages; `<maximumpo2>` is bar in both.
`<mix><n2>`, `<ar>` and `<h2>` are not written: §6.3 models the remainder as nitrogen and
does not model argon or trace gases.

`cylinders[].role` and `cylinders[].usage` have no UDDF slot — the format has no manifold or
sidemount representation, so there is nothing to write `usage` into. A cylinder's vessel is
the one thing about its hardware UDDF can say, below.

**A cylinder linked to its vessel (§6.3) gets a second `<link>`**, after its mix's, naming
the vessel's piece under `<equipment>`, and it keeps its own `<tankvolume>`: the vessel's
`<tank>` carries one too. UDDF says a volume the `<tank>` gives need not be repeated in a
`<tankdata>` linking it, and calls a file that repeats it less than thoroughly built, but it
also makes the `<tankdata>` figure an override, so stating both is conforming — and the
readers this export serves take a cylinder's size from `<tankdata>` alone and follow no
equipment link (*Known consumer artefacts* below), so a size stated once, on the vessel,
would reach them as no size at all. A linked cylinder that records no volume of its own
writes none on `<tankdata>`, and a reader then takes its vessel's back, as UDDF defines the
absence: the one shape here whose round trip gains a value.

**UDDF records no cylinder numbering.** A reader recovers one by counting `<tankdata>`
elements in file order, and only where the profile asks for a numbering — a pressure
channel, or a gas switch naming the cylinder it switched to. So `gas_number` survives in
exactly one case: numbered from 0 by position, on a dive whose profile needs a numbering.
Anything else — a label that is not its position, or a dive with no profile at all — is
reported, there being nowhere in the file to put it.

### Profiles

**Every reading keeps its own instant.** UDDF puts everything recorded at one instant inside
one `<waypoint>`, so the waypoints are the **union** of every channel's times, and a
waypoint carries only what was measured at that instant — a temperature taken between two
depth samples becomes its own waypoint, with a `<divetime>` and a `<temperature>` and no
depth.

**Differs from the reference writer**, and this is the largest of them. It snaps every
other channel onto the depth axis and *drops* a reading that cannot reach a waypoint within
half the depth channel's typical interval, because two importers mishandle a depth-less
waypoint in opposite and equally fatal ways: Subsurface silently discards it (a 706-sample
temperature curve arrived as 29 in one measured case) and divelogs.de reads its missing
depth as **zero**, producing a stored profile that saws between the seabed and the surface
on every other sample. Those are the right trades for a file written *for* those two
consumers and the wrong ones for a file written to be read back, where a dropped reading is
data loss and a moved timestamp is a reading presented as measured where it was not. See
*Known consumer artefacts* below.

`waypointType` is an `xs:sequence`, and the children written go in this order: `<cns>`,
`<calculatedpo2>`, `<depth>`, `<divetime>`, `<pulserate>`, `<setmarker>`, `<switchmix>`,
`<tankpressure>` (repeatable), `<temperature>`, `<divemode>`, `<gradientfactor>`,
`<nodecotime>`. That is the XSD's own order and not a preference — `<cns>` comes third in
the type and therefore first in a waypoint that carries no alarm or battery reading, while
`<nodecotime>` is last of all.

**`<divetime>` is `xs:float` seconds** and the axis is milliseconds, so a time is divided by
a thousand in decimal: a whole second is written as the integer it is, and a millisecond
that is not a whole second as seconds with the fraction — `1200.02` — which a reader
multiplies back to exactly `1200020`. The self round trip is exact, and a document whose
samples all fall on whole seconds writes no fraction at all.

Channel units: depth centimetres → metres, temperature hundredths of °C → Kelvin, pressures
tenths of a bar → Pascal, ppO₂ hundredths of a bar → bar, CNS tenths of a percent →
percent, `ndl` seconds → seconds, `gradient_factor` whole percent → the documented fraction,
÷ 100, `heart_rate` whole beats per minute → beats per second, ÷ 60. Each but the last is a
decimal factor, and doing the arithmetic in decimal is what makes a round trip through Kelvin
land back on the number it started from.

**`<pulserate>` is the one channel whose factor does not terminate.** A whole beat over 60 is
no decimal UDDF can state exactly, so a heart rate of `83` goes out as `1.3833…` at the
precision the writer gives every other float, and a reader multiplying back by 60 and
rounding to the beat — the only grain §5.1 gives the channel — lands on `83` again. UDDF
3.2.3 adds `<heartrate>` for the same quantity in the same unit; this writer declares 3.2.2,
whose waypoint has `<pulserate>` and nothing else for it, and `uddf-mapping.md` says why the
newer element is not one a writer should rely on being read back.

**The per-waypoint `<gradientfactor>` goes out as the documented fraction**: §6.4's whole
percent divided by 100, so a `gradient_factor` of `67` is
`<gradientfactor>0.67</gradientfactor>`. It is the **only** gradient factor this writer
emits — `<gradientfactorlow>` and `<gradientfactorhigh>` exist in UDDF only inside
`<decomodel><buehlmann>`, and `<decomodel>` is dropped whole for the reason below, so a
document's `gf_low` and `gf_high` reach the file nowhere at all.
`uddf-mapping.md` keys the percent-or-fraction
question on the generator, and **this writer is not a generator that table names** — it
stamps `<generator><name>divejson convert</name>`, and the table's one row is
`Shearwater Cloud Desktop`. So a file this writer produces is read back by the *other*
branch of that rule, the fraction one, and a written `0.67` comes back as `67`. Writing
whole percent instead would come back as `6700`: the round trip a writing document exists
to prevent, and one no conformance pair would catch, since the corpus never reads a written
file back ([divejson/divejson's CONTRIBUTING.md](https://github.com/divejson/divejson/blob/main/CONTRIBUTING.md#adding-an-adapter),
*the checks the corpus cannot make*).

*Rejected:* adding this writer to the generator table so it could write whole percent. The
table exists to record what a **third party's** files need read differently; a writer that
has to be in it to be read correctly by its own reader is a writer producing files nobody
else can read correctly, which is the opposite of the point.

**The recording's `mode` is written as `<divemode type>` on the first waypoint**, in UDDF's
spelling: `open_circuit` → `opencircuit`, `closed_circuit` → `closedcircuit`, `semi_closed`
→ `semiclosedcircuit`, `freedive` → **`apnoe`**. `divemodeType` spells a freedive twice,
`apnoe` and the `apnea` added beside it in 2017; `apnoe` is written because it is the older
of the two and every 3.2.x reader knows it, while `uddf-mapping.md` reads both. A **`gauge`**
recording is reported `dropped`: `divemodeType`'s five values do not include one, and
writing the nearest is the kind of guess §5.4 forbids.

`profile.duration` is not written anywhere: UDDF records no duration for a profile, and
§6.4 defines the member as the span of the samples, which a reader takes off them. A
document whose `duration` is not that span is reported.

`profile.ceiling` has no UDDF slot: the only per-waypoint element is `<decostop>`, whose
`@duration` is `use="required"`, and a ceiling sample says how deep the obligation was and
never how long the stop should last.

`profile.tts` and `profile.surface_gradient_factor` have no UDDF element at all — there is
no time-to-surface element in 3.2.1 and no surface gradient factor — so both are reported
`dropped`, which is what a member outside the carried set gets.

**`deco_model` is reported `dropped`, and that is a fact about UDDF.** The XSD makes
`<decomodel>` an `xs:all` of `<buehlmann>`, `<rgbm>` and `<vpm>` with none of the three
optional, and each of those types requires at least one `<tissue>` carrying a half-time and
its coefficients. A DiveJSON deco model carries a family, a name and a gradient-factor pair
and no tissue table, so there is no way to write one and stay valid against the schema this
writer's pairs are held to. Nothing is invented to satisfy a required element — this
document's own first rule, and §5.4's. Shearwater Cloud Desktop ships
`<decomodel><buehlmann>` with the pair alone, which is evidence the XSD is stricter than
practice and not a licence to match it: the XSD assertion is what holds element order right
across this writer, and exempting one element from it would cost more than the member is
worth. *Rejected:* writing Shearwater's shape and skipping the assertion for `<decomodel>`.

Events:

| DiveJSON event | UDDF |
| --- | --- |
| `deep_stop`, `safety_stop`, `bookmark` | `<setmarker>` carrying the type as its text |
| no `type`, with a `label` | `<setmarker>` carrying the label |
| any other `type`, with a `label` | `<setmarker>` carrying the **label**; the type is reported `dropped` |
| `gas_switch` with a `gas_number` | `<switchmix ref>` naming that cylinder's mix |

Four cases lose something, each reported:

- **A typed event with no label** is dropped rather than written as the word its type spells,
  which would come back as an event labelled `ppo2_high` — a label the document did not have,
  and the device's wording is what §6.6's `label` holds.
- **A named type carrying a label** keeps the type and loses the label. `<setmarker>` is one
  string with no type beside it, and the three named types are the only thing a round trip
  through it has to go on.
- **A type outside those three, carrying a label**, is the mirror of it: the label is written
  and the type is lost. That way round because the label is the half UDDF can carry back —
  `<setmarker>ppo2_high</setmarker>` would return as an unclassified event labelled
  `ppo2_high`, where `<setmarker>PO2 High</setmarker>` returns as the marker the diver saw.
  *Rejected:* dropping every such event, which would lose the whole alarm class in the one
  direction this writer exists to make less lossy.
- **A gas switch naming a cylinder this dive does not have** is dropped: `<switchmix ref>`
  is an `xs:IDREF` and there is nothing valid to point it at. Pointing it at another dive's
  mix would say the diver breathed a gas they did not carry.

`waypointType` allows one `<setmarker>` and one `<switchmix>`, so a **second** event of
either kind on one instant is dropped and reported.

**Differs from the reference writer**: it joins simultaneous markers with `"; "` rather than
dropping the later one, which is right for a file a human is reading and wrong for one being
read back, where the join returns as a single event whose label is two labels.

## What is never written

The members this writer never writes. Each is reported once per record that carries it,
and most have nowhere in UDDF to go; the three rows that say *not written* have a slot this
writer leaves empty:

| DiveJSON | why not |
| --- | --- |
| `courses` | `<divetrip>` is the nearest thing and a training course is not a trip; folding one in would make a reader show "PADI Open Water" as a holiday, beside the real trips already there |
| `certifications` | not written — see the note below |
| `gear_sets` | `<equipmentconfiguration>` describes how pieces are rigged together, which is not a named set of them |
| `gear_service_schedules`, `gear_service_records` | not written — see the note below |
| `species`, and every dive's `sightings` | not written. The slot is `<informationafterdive><observations>`, whose `<species>` would carry a sighting's count as `<abundance>` and its note as `<notes>` — a sighting's `abundance` band is neither that element's integer nor a value of its `occurence` attribute, which says how the animals occurred and not how many there were, so the two members share a name and not a meaning — but a `<species>` sits under a class inside `<vertebrata>`, `<invertebrata>` or `<flora>`, and even the catch-all each group ends in, `<vertebratavarious>`, `<invertebratavarious>` or `<floravarious>`, is a choice among the three. §6.11 carries no classification, so a writer choosing one invents it (§5.4). The spelling UDDF gives for animals whose class is not known, their names in a `<fauna><notes>` paragraph, carries no count and no note and reads back as a remark, the reason an insurance's `number` is not written to `<notes>` either. `<site><ecology>` is no home for them: it is what a site is known for, where a sighting is what one dive saw |
| a record's `created_at` | no slot on any of them |
| `gear` `rented`, `archived`, `archived_at`, `dive_count`, `dive_time`, `working_pressure`, and `volume` and `material` on an item not written as a `<tank>` | no slot |
| `diver.emergency_contacts` | UDDF has no element for one, and `<owner>` describes the logbook's owner and nobody else |
| `diver.insurances[].number` | `insuranceType` holds a `name`, `aliasname`, `issuedate`, `validdate` and `notes`, with nothing for the identifier the insurer knows the diver by. `<notes>` would read back as a remark, and `<personal><membership memberid>` as a membership, which a reader cannot tell from a club's |
| `diver.portrait_file` | `<owner>` has no image element. A `<notes><link>` to a `<mediadata><image>` names a file by path, whose bytes a UDDF file does not carry, and reads back as a linked picture with no role — `uddf-mapping.md`'s *Diver* section says why no linked image is read as a portrait |
| a recording's `source_files`, `started_at`, `salinity` and oxygen clocks, its device's `firmware`, and every recording after the first, its `surface_pressure` included | UDDF gives a dive one `<samples>` and one `<surfacepressure>`, `equipmentPieceType` no firmware element, and nothing at all a salinity setting or an oxygen clock's two ends could go in — *Devices* and *Dives* above have each answer, and why the device of a dropped recording is kept even so |
| `trips[].parts[].location.bbox` | `geographyType` carries a point, not a box |
| a site's `external_ids`, `water_type`, `entry_types` and `tags` | no slot — *Sites and trips* above |
| `sites[].location.position` and `bbox` | a site's `<name>` is its own, so the locality gets only `<geography><location>` and that slot holds `location.name`; `<geography>`'s coordinates are the site's pin, and the box has nowhere either — *Sites and trips* above has the asymmetry with a part |
| `contacts[].roles` | no element; *Contacts* above says when it is reported |
| a link's `label` | `contactType`'s `<homepage>` holds an address and nothing beside it; *Contacts* above |
| `links` on a gear item and on a trip | no slot. UDDF's `<link>` names an element in the file by its id, never an address, and the only `<homepage>`s near either record belong to somebody else's contact block — a piece's `<manufacturer>` and its purchase's `<shop>`, a part's `<accomodation>` — so a manual's address written there would say the maker's homepage is that page, and an itinerary's the hotel's. A course's go with the course |
| `contacts[].position` | no slot: `<divebase>`, `<shop>` and `<accomodation>` carry no `<geography>`, and `addressType` holds no coordinates — only a `<site>` and a `<trippart>` have one, and a part's is where the part was |
| `contacts[].external_ids` | no slot: `<divebase>`, `<shop>` and `<accomodation>` hold no identifier from outside the file, as a `<site>` holds none for a site's, and the `id` each carries is the file's own |
| `contact_uuid` on a course, a certification or a service record, and a certification's `instructor_uuid` | the record has no slot (above), and its reference goes with it |
| `trips[].people`, `courses[].people` | `<trippart>` links only a dive base, and UDDF has no course; *People* above |
| a dive's person reference with a role other than `buddy` or `guide`, or with `guide` where the dive has no `<divebase>` | the role has no spelling there; the reference goes out as a plain link, and *People* above says why |
| a record's `extensions` | producer-defined members (§5.5) |

An **empty** note — `notes: ""` — is not written either: `<para></para>` and no `<notes>` at
all are the same file to every reader, every XML reader here taking an empty element as
absent. It is a value UDDF has no spelling for rather than one a writer chose to drop, and
it is reported.

**Three of those rows are "not written" rather than "no slot", and it is worth being exact
about which.** The species row carries its own reason. For the other two,
`uddf-mapping.md`'s *Deliberately not mapped* table gives `courses` and `gear_sets` no slot
and gives certifications and gear service rows of their own, each naming the element that
exists and saying why it is not read. Going out, the schema does carry
`<owner><education><certification>` and a pair of `<serviceinterval>`/`<nextservicedate>`
elements on every equipment piece — neither of which is what DiveJSON holds (§6.14 keeps a
schedule and §6.15 the services performed against it, where UDDF's two elements are a plan
on one piece with no history behind it), and neither of which any file on record uses. A writer that filled them would be the first to, with no
reader to check the guess against. Mapping either is a change to what the format says it
carries, so it starts in the specification.

## Known consumer artefacts

What a consumer will make of a file written this way, as distinct from what a correct reader
makes of it. Recording them here saves the next reader the round trip; they are the mirror
of `uddf-mapping.md`'s section of the same name.

- **Subsurface discards every depth-less waypoint on import.** A file written here puts a
  reading on its own instant, so a temperature or pressure sampled between two depth samples
  is a depth-less waypoint and Subsurface will not keep it. The depth channel arrives whole.
- **divelogs.de reads a missing depth as zero**, so the same waypoints arrive as a profile
  that saws between the real depth and the surface.
- **Subsurface reads no trip element at all**, and the only equipment it reads is the dive
  computer's model. Trips and gear **are** written here — the loss is on the import side,
  in `uddf.xslt`, and not in the encoding. The same stylesheet takes a cylinder's size from
  `<tankvolume>` inside its `<tankdata>` loop and never from the `<tank>` it links, which is
  why a linked cylinder's volume goes out on both.

A writer for a specific consumer rather than for interchange should snap its channels onto
the depth axis the way the reference writer does, and accept the loss that costs. That is a
choice about the consumer, not about the format, which is why it is not this document's
default.
