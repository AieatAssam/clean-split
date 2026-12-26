// The claim on number fourteen: text only. Plain C++, no Unreal types. How to stage it is in Ending.md.
#pragma once
namespace ob::words {
struct Line { const char* id; const char* who; const char* text; };
// One paper form. The first two entries are typed, the third is the blank the player fills.
constexpr const char* ClaimTitle = "Claim form, Ceres registry";
constexpr const char* ClaimRows[][2] = {
 {"Rock", "No. 14, Deep Field. Ice, sound all the way through."},
 {"Found by", "G. Niemi"},
 {"Filed by", "Yard 3, for the Wren"},
 {"Holder of the water", ""}};
constexpr const char* ClaimNote = "In pencil: I asked if it could be two names. It is one name to a claim. R.";
constexpr const char* ClaimSign = "Sign it";
constexpr const char* ClaimLater = "Leave it on the table";
constexpr const char* ClaimOnce = "The registry files a claim once. It cannot be changed afterwards.";
constexpr const char* ClaimWaiting = "The form for number fourteen is on Rosa's table.";
constexpr Line BeforeForm[] = {
 {"R25", "Rosa", "About fourteen. I said I would decide who hears first. The form is still on my table. I have kept it quiet all this while. Water and Power would call that prudent. You opened it, so it wants your name."},
 {"Vo15", "Gunnel's log", "Filled in the form for fourteen again. Got as far as who the water goes to. Put the pen away."},
 {"R26", "Rosa", "I asked around, and did not say why. They all gave me a good reason. I went home annoyed."}};
struct Answer {
 const char* name;    // what goes in the blank, and on the button
 const char* does;    // where the water goes
 const char* voice;   // someone who would get it, in their own words
 const char* from;    // who said it
 const char* pencil;  // Rosa's note beside the name: who goes without
 Line after[2];       // spoken once it is signed, in this order
 const char* seen;    // one line of news on the yard page the same evening
 const char* letter[3];  // see LetterHours
};
constexpr double LetterHours[3] = {1, 5, 15};  // hours of play after signing. One hour of play is 60 of State.hours
constexpr Answer Answers[4] = {
 {"", "", "", "", "", {{"", "", ""}, {"", "", ""}}, "", {"", "", ""}},
 {"The city", "Straight into the mains, for whoever turns a tap.",
  "The clinic washes sheets on Thursdays. The other days we turn them over.", "Birgitta Lantto, who used to run the water plant",
  "The boats that bring the city its ice. Some of them have never had another run.",
  {{"R27", "Rosa", "It goes into the mains tonight. I will tell the ice crews myself. They will want somebody to shout at."},
   {"Vo16", "Gunnel's log", "City room. Ninety seconds of shower. The girl next door sings, so she knows when to rinse."}},
  "The bath house on the crater's third level has its lamps on for the first time since you came.",
  {"From a stairwell in the crater city: it ran brown, then it ran clear. We all came out on the stairs to see whether the others had it too.",
   "From an ice boat tied up at Yard 211: there has been no city run since the mains came on. We are fitting her out for metal. If you know a rock that forgives beginners, tell us.",
   "From a school in the crater city: first swimming lesson. A splash takes so long to come down here that we have had to make a rule about it. From the water plant: fourteen is down a twelfth in its first year. The figure is on the wall by the door."}},
 {"The Awning", "To the yards, for polymer, and polymer starts with water. It brings one section of forty home a year sooner.",
  "The polymer reactor has stood dry for eleven weeks. We dust it.", "The shift lead at Yard 88",
  "The city. They will smell it going past.",
  {{"R28", "Rosa", "Then it is sails. The city will hear that we had water and sent it past them. I would rather they heard it from me."},
   {"Vo17", "Gunnel's log", "Kiruna had two weeks of snow this winter. My sister kept the sledge out in case of more."}},
  "Four tankers have left for the Deep Field, empty. One of them is Yard 88's old ore boat with the doors welded shut.",
  {"From Yard 88: the polymer line ran all night. We had forgotten how loud it is. Nobody has asked us to stop.",
   "From a laundry in the crater city: it is still Thursdays. We heard what you found and where it went. I have a sister in Antofagasta, so I have not said what I think.",
   "From a bus depot in Jharkhand: in the hot months the noon bus has been leaving at five in the morning. We are printing this year's timetable with it back at noon."}},
 {"Water and Power", "Metered, a little each year, by the people who already look after the pipes.",
  "The last ice we put on the chart was gone in six years. Propellant, mostly. So this one we left off.", "Stephen Mahto, claims lawyer, Water and Power",
  "Everybody, a bit, for thirty years. And they get to keep the cap.",
  {{"R29", "Rosa", "Water and Power have signed. The meter book stays out on their front counter. I have told them what time I finish work."},
   {"Vo18", "Gunnel's log", "Lost a pump at two in the morning. Water and Power had someone here by three. No bill."}},
  "Number fourteen is on the public chart. Two Water and Power boats are moored there with their lamps lit.",
  {"From the front counter at Water and Power: the meter book is out, as agreed. We have had to tie the pen to it.",
   "From Yard 61: we went and read the book. You knew before we did, and you signed it back to them. We will buy our steel somewhere else for now.",
   "From S. Mahto, Water and Power: a main went in the east ring last week and nobody's tap stopped. People do not write to a yard about that, so I am."}}};
}  // namespace ob::words
