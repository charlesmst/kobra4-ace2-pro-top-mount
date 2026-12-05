# Anycubic Kobra 4 – ACE 2 Pro top mount

A screwless shelf that puts an **Anycubic ACE 2 Pro** on top of an **Anycubic Kobra 4**.
The front of the shelf rests on two seats that hook over the printer's white end caps,
and two legs carry the back of it down to the table, so the ACE's weight is shared
between the printer and the table.

It is a remix of [“Kobra 3 ACE PRO - Top Mount” by Chad_Taylor](https://www.printables.com/model/1170302-kobra-3-ace-pro-top-mount)
(CC BY 4.0), rebuilt from scratch in Python for the Kobra 4 and the ACE 2 Pro. See [CREDITS.md](CREDITS.md).

![The mount on the printer](images/k4_mounted_preview.png)

![How it goes together](images/k4_how_it_mounts.png)

## Features

- **No screws, no changes to the printer.** The seats hook into the recess in the
  Kobra 4's end caps and the shelf is glued on top of them.
- **Fits a 260 mm bed.** The shelf is split into four quarters that lock together
  with dovetails.
- **Prints without supports.** Every part was checked for overhangs that would
  start in mid-air.
- **The legs set their own length.** Each leg is two pieces joined by a square
  coupler. Glue it while the foot rests on the table and the leg fits your printer.
- **Cable groove.** A snap-in groove on the inner face of each leg holds the ACE's
  power cord.

## Layout

| Folder | What's in it |
|---|---|
| [`plates/`](plates) | Print plates (3MF), laid out for a 260 mm bed |
| [`stl/`](stl) | Each part on its own, already turned to its printing side |
| [`assembly/`](assembly) | The whole mount on a stand-in printer, as 3MF and GLB |
| [`images/`](images) | Renders used in this README |
| [`scripts/`](scripts) | The Python that generates everything above |
| [`superseded/`](superseded) | Earlier attempts, kept for reference |

## What to print

Everything was printed in PLA at 0.2 mm layers (Anycubic Slicer Next, “0.20 mm High
Quality”), no supports. The 3MF plates are already laid out for a 260 mm bed.

| Plate | Parts | Qty |
|---|---|---|
| [`k4_cap_seat_plate.3mf`](plates/k4_cap_seat_plate.3mf) | End-cap seats, left and right | 2 |
| [`k4_shelf_front_plate.3mf`](plates/k4_shelf_front_plate.3mf) | Shelf, front quarters | 2 |
| [`k4_shelf_back_plate.3mf`](plates/k4_shelf_back_plate.3mf) | Shelf, back quarters | 2 |
| [`k4_top_mount_legs_plate.3mf`](plates/k4_top_mount_legs_plate.3mf) | Upper and lower leg pieces, left and right, plus two couplers | 4 + 2 |

The single parts are also in [`stl/`](stl):

- `k4_cap_seat_{left,right}.stl`
- `k4_top_mount_shelf_{front,back}_{left,right}.stl`
- `k4_top_mount_leg_{upper,lower}_{left,right}.stl`
- `k4_top_mount_coupler_x2.stl`, which you print twice

[`k4_top_mount_lower_legs_plate.3mf`](plates/k4_top_mount_lower_legs_plate.3mf) holds just the two
lower leg pieces and two couplers, in case you need to reprint them.

## Assembly

1. **Seats.** Hook each seat's front tooth into the recess on the front of the end cap,
   then rock the back of the seat down over the cap.
2. **Shelf.** Glue the four quarters together at the dovetails, on a flat surface.
3. **Shelf on the seats.** With the seats sitting on the caps, glue the shelf flat
   on top of them. The seats' front edge lines up with the shelf's front edge. Gluing in
   place keeps everything aligned.
4. **Upper legs.** Glue the upper leg pieces under the back corners of the shelf. Pegs on
   the legs go into holes in the shelf. The cable groove faces inward.
5. **Lower legs.** Glue a coupler fully into the top of each lower piece. 30 mm goes in
   and 47 mm sticks out.
6. **Join the legs.** Put glue in the upper piece's socket and slide it down over the
   coupler until the two pieces meet. Check that the foot is flat on the table and the
   shelf is level, then leave the glue to cure.
7. **Feet.** The foot flares **inward and backward**. Its outer side is flush with the
   leg. If a foot points outward, you have swapped the left and right lower pieces.
8. Snap the ACE's power cord into the groove and set the ACE into the shelf's rim.

You need about **12 cm of free space behind the printer** for the legs and feet.

## Measurements and adapting it

The model is fully parametric. These are the main numbers, measured on a real Kobra 4:

| What | Value | Where |
|---|---|---|
| Table to the top of the white end caps | 464 mm | `CAP_TOP_Z` in `scripts/make_top_mount.py` |
| Across both seats, outside to outside | 381 mm | `ACROSS_SEATS` in `scripts/make_cap_seat.py` |
| Top beam, front to back | 57 mm | `scripts/make_cap_seat.py` |
| End cap, front to back / side to side | 58 / 41–43.5 mm | `scripts/make_cap_seat.py` |
| Recess in the cap's front | 23 mm wide, from 6 mm below the top | `scripts/make_cap_seat.py` |
| ACE 2 Pro body | 368 × 291.5 × 236.5 mm | `scripts/make_riser.py` |

If your table-to-cap height is a little more than 464 mm, glue the leg joint with a gap
of a few millimetres. If it's very different, change `CAP_TOP_Z` and regenerate.

## Regenerating the files

```bash
pip install -r requirements.txt
cd scripts
python make_cap_seat.py          # seats, their plate and preview
python make_top_mount.py         # shelf quarters, legs, couplers, plates, assembly (.3mf/.glb), preview
python make_shelf_plate.py front # shelf plates (run after make_top_mount.py)
python make_shelf_plate.py back
python make_mount_render.py      # images/k4_mounted_preview.png
python make_mount_explained.py   # images/k4_how_it_mounts.png
```

Each script writes into the matching folder at the top of the repository.
The render scripts use Arial from `C:\Windows\Fonts`. On other systems, point `font()`
at another TrueType font.

The other scripts:

- `make_joint_test.py` prints a small dovetail, socket and coupler test.
- `make_leg_spacer.py` makes a 15 mm spacer that lengthens a leg at the joint, for
  testing heights.
- `make_riser.py` holds shared helpers (output folders, 3MF/GLB writers, renderer). It
  also holds the first, superseded riser design, and run on its own it writes that
  design into `superseded/`.

[`superseded/`](superseded) keeps earlier attempts for reference: a saddle over the beam,
wedges, fit-test gauges, a foot spacer and the first riser. They are not needed to build
the mount, and their scripts expect to sit in `scripts/`.

## License

[CC BY 4.0](https://creativecommons.org/licenses/by/4.0/), the same as the original.
See [LICENSE](LICENSE) and [CREDITS.md](CREDITS.md).
