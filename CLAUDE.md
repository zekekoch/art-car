# Art car: notes for anyone (person or agent) working in this repo

## Read before touching anything on the Sevcon

`docs/vehicle-facts.md` is the record of what has been measured or confirmed on the car, with sources. Read it before designing, wiring or documenting anything that connects to the Sevcon Gen4 DC. Where it disagrees with a manual, a README or a drawing, it wins; fix the other document.

Facts that have already been got wrong once:

- **The Sevcon's CAN port is isolated from B−** (measured 3 December 2026). Its reference is CAN Ground (Sevcon pin 22). Connect CAN High (Sevcon pin 8), CAN Low (Sevcon pin 15) and CAN Ground (Sevcon pin 22) to a transceiver at logic potential. Never tie CAN Ground to B1−, and do not put an isolated transceiver with its bus side on B1− in the path (M3's U3, ISO1050, must stay unfitted).
- **CAN Low is Sevcon pin 15; pin 23 is the termination link**, not CAN Low.
- **The controller is a Gen4 DC**, not an AC Gen4. Use `manuals/Gen4 DC Product Guide.pdf`.
- **The throttle, FWD, REV and FS1 inputs are referenced to B−**, unlike CAN. They stay isolated from logic ground.

## When something new is measured on the car

Record it in `docs/vehicle-facts.md` with the date, the readings and how they were taken, then correct every README and site page (`plan/`) that says otherwise. A fact that lives only in a chat or in an agent's private memory is not recorded.

## Writing

- Name a pin and give its number together: "CAN Ground (Sevcon pin 22)", never a bare "pin 22".
- Name a board connector by what it connects to, with its reference after: "M1's Sevcon connector (J11)", "M3's Sevcon switches connector (J63)", never a bare "J11". The same goes for its pins: "REV on M3's M1 connector (J60 pin 5)".
