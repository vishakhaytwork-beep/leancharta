import Leancharta
/-! Prints what the main theorems rest on. tools/audit.sh fails if anything but Lean's standard axioms appears. -/
open Charta
#print axioms Text.splice_bytes
#print axioms Change.apply_splice
#print axioms Provision.replays_sound
#print axioms Provision.asOf_after_last
#print axioms PA1911.replays
#print axioms PA1911.traced
#print axioms PA1911.typesetting_only
#print axioms PA1949.replays
#print axioms PA1949.traced
#print axioms PA1949.typesetting_only
#print axioms HRA1998.replays
#print axioms HRA1998.traced
#print axioms HRA1998.typesetting_only
#print axioms Text.occurs_sound
#print axioms Examples.lords_three_sessions
#print axioms Examples.lords_two_sessions
#print axioms Examples.five_years_repealed_2011
#print axioms Examples.thirteenth_protocol
