// Texts for the five Works. Order and stage names as in Works_ (Data.h). Plain C++, no Unreal types.
#pragma once
namespace ob::words {
struct StageText { const char* name; const char* needs; const char* seen; };  // needs: what to bring, in words; the amounts and the delivery rule come from Works_. seen: what people see once it is raised
struct WorkText { const char* name; const char* place; const char* what; StageText stage[5]; };
constexpr WorkText WorkWords[5] = {
 {"Ceres Mirror", "Above the crater city", "Daylight for the whole city, not only the square under the first segment.", {
  {"Footings", "Building block, and steel to pin it to the crater rim.", "Grey blocks stand round the rim with nothing on them. One already has your yard's number painted on it."},
  {"Ring frame", "Steel, and finished frames, for a ring that can turn.", "A dark ring stands round the first segment. From the city it looks like a pencil line round the light."},
  {"First petals", "Glass for the petals. Each one wants a frame behind it and a motor under it.", "People in the market square have shadows. The children are treading on each other's."},
  {"Second petals", "More glass. The outer petals get chrome steel at the back, because plain steel bends in full sun.", "The light reaches the far side of the square. The stall that had the good spot has been to complain."},
  {"Trim and focus", "The last of the glass and chrome steel, and control cores to keep the petals agreed on where to point.", "The light used to slide off the square before lunch. It stays put now, and goes down slowly at the end of the second shift."}}},
 {"Vesta Tether", "Vesta", "A line from the ground to orbit. Ore goes up it on a motor.", {
  {"Anchor", "Building block to fill the pit. Steel and polymer are cast into it for the line to grip.", "There is a hole in Vesta with a collar of lamps round it. Boats slow down to look in."},
  {"Pilot line", "Polymer and steel in one thin cord, with copper through it to carry a signal.", "One lamp over Vesta stays put while the stars go round. The line up to it is too thin to see, and boats have been told about it twice."},
  {"First strand", "Polymer for the length and chrome steel where it wears. Copper as before.", "Once a turn the Sun catches the flat of it, and there is a bright scratch from the ground to the lamp."},
  {"Second strand", "The same again, with magnets in place of the copper. The climbers will ride on them.", "Two scratches now, and a gap between them you could fly a Wren through. Somebody has."},
  {"Climbers", "Motors, mostly. Magnets and chrome steel to hold them to the line, and polymer to patch what they wear away.", "A light goes up as another comes down, and the drivers flash their lamps when they pass. There are beans growing in the old landing tower."}}},
 {"Ring Barges", "Saturn's rings and the ice berth at Ceres", "Barges that fetch ice from Saturn and do not need a crew.", {
  {"Loading arm", "Frames and motors for the arm, and propellant for the tug that holds it straight.", "An arm stands out over an empty berth. So far it has loaded one crate of onions, eleven times."},
  {"First barge", "Frames for the hull and propellant for the trip. The water goes round the cabin, against the radiation.", "She leaves with two people aboard, who have brought cards."},
  {"Pilot sets", "Circuits, and drones to be the hands. She still needs propellant.", "The barge goes out with nobody in her. Two of the yard crew wave her off anyway."},
  {"Second barge", "Frames and propellant for another hull, and drones to run her from the start.", "The first barge is back with frost standing on her as long as your arm. The second goes out past her."},
  {"Ring station", "Frames and drones to build it, and a great deal of propellant to get it there. The nitrate is for ice charges.", "There is a new lamp on the chart, out at the rings. The ice that comes in now has been cut square."}}},
 {"Trojan Yard", "The rocks ahead of Jupiter", "A shipyard big enough to lengthen any hull you own.", {
  {"Slipway", "Building block to lay it on, and frames on top. The motors haul a hull along.", "There is a long flat cradle among the dark rocks. Boats are tied along it, and one has washing in the port."},
  {"Gantry", "Frames for the legs and motors to walk it. The circuits are there so it stops when told.", "The gantry walks up and down the slip all shift with nothing on the hook. The driver is practising."},
  {"Plate shop", "Chrome steel to cut the rollers from, and motors to turn them. Magnets lift the plate.", "Plate comes off the rollers straight. The first sheet is a table in the canteen now."},
  {"Tool room", "Chrome steel and magnets for the jigs. The control cores run the lathes.", "The tool room lends nothing out. The door has a list of names on it, and what each of them still has."},
  {"First keel", "Chrome steel for the keel. The welding rigs take magnets and control cores, and drones do the underside.", "A keel lies in the cradle. The welders have chalked the hold in bigger than the drawing."}}},
 {"Deep Antenna", "Outside the last buoy", "It hears rock that nobody has flown to yet.", {
  {"Mast", "Frames, and copper to earth it.", "A mast stands on a small dark rock past the last buoy. It is holding up nothing."},
  {"Feed horn", "Copper and circuits for the horn. The rare-earth phosphate goes into the filters.", "The horn is bolted on and points at its own feet. There is no dish for it to look at yet."},
  {"Cold receiver", "Coolant, a great deal of it, round a magnet. The leads are platinum.", "There is frost on the hut under the mast. The crew inside wear coats, and whisper, though they need not."},
  {"Main dish", "Glass for the dish, with a platinum skin. Magnets pull it into shape.", "When the dish turns, a whole row of stars goes out. The relay crew have asked for some warning."},
  {"First light", "Control cores and platinum. The presolar grains are to tune it by, since nothing older can be had.", "The first voice it picks up is a survey boat, a long way out, asking what day it is."}}}};
}  // namespace ob::words
