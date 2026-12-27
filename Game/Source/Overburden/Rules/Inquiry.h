#pragma once
#include "Rules.h"

namespace ob::inquiry {
struct Reply {
 const char* action;
 const char* terms;
 const char* answer;
 const char* later;
};
inline constexpr const char* deadline[] = {
 "Reply before bringing the news from six back to Rosa.",
 "Reply before bringing back a sample from eleven.",
 "Reply before bringing back ice from fourteen.",
 "Reply before signing the water claim."
};
struct File {
 int job;
 const char* title;
 const char* speaker;
 const char* opening;
 Reply replies[2];
};

inline constexpr File files[] = {
 {8, "The missing tow", "Rosa",
  "I found a tow charge in her accounts. The Wren flew home under her own power. Ivo, the tug skipper, owes us a trip. What shall I send for?",
  {{"Bring back the tug's recorder", "The tug brings two frames for the beacon line.",
    "Ivo: I kept the tape. She called me six times that night. Told me to leave the recorder on while I pumped.",
    "Rosa: I slowed the tape down. Under the pump noise you can hear Ivo reading out the coordinates of six."},
   {"Bring Ivo to Yard 3", "Ivo brings two circuits from the repair shop.",
    "Ivo: She stood at the dock with a stopwatch. Timed me braking with a full tank, then made me do it again empty.",
    "Rosa: I ran the burn times through our scales. Forty tonnes. He put down an empty tank on the customs slip."}}},
 {12, "The stamp on six", "Rosa",
  "Water and Power stamped a work order into the cap. Birgitta ran the water plant. Mahto keeps the originals for the company. Who gets the rubbing?",
  {{"Ask Birgitta in private", "Keep Yard 3 off the register. Receive two spare motors.",
    "Birgitta: That's my stamp. I signed for six to be pumped into the city mains. We waited up all night for the pressure to rise.",
    "Birgitta: Found the slip in the clinic accounts. Twelve tonnes came in through the laundry hose at four in the morning."},
   {"Request the original from Mahto", "Yard 3 goes on record. The registry pays 18,000 cr before deductions.",
    "Mahto: Your name is on the request now. The order says forty tonnes for the city. There's a second signature under the fold.",
    "Mahto: The fuel buyer signed for twenty-eight tonnes. Your request is on the public register. Ivo called my office twice."}}},
 {16, "Frost from eleven", "Birgitta",
  "There's salt in the frost and a speck of dye from a seal. I've only got enough for one test.",
  {{"Compare it with the clinic sample", "The clinic sends three frames and a motor for your rig.",
    "Birgitta: The salt matches a sample from the clinic. We spent a week scraping that scale off the steriliser.",
    "Birgitta: Gunnel signed for the twelve tonnes at the clinic. The nurse remembers her staying to mend the hose."},
   {"Check the seal dye", "Mahto sends four magnets for the relay.",
    "Mahto: Violet. Our emergency stock. I signed out two tins to the tug that night. Gunnel brought one back unopened.",
    "Mahto: Found the tin. Gunnel scratched 14 into the lid. I thought it was a shelf number."}}},
 {20, "The second copy", "Rosa",
  "The registry sent the last fuel invoice. Of the forty tonnes pumped out of six, twelve went to the clinic and twenty-eight went for fuel. Who gets the invoice?",
  {{"Give it to the tug crews", "Skippers go on record. New contracts pay 10% more.",
    "Ivo: I've put my own name beside the fuel run. Tomorrow the boats start posting their weights on the dock wall.",
    "Ivo: They took me off the fuel run. The next skipper put his weights up beside mine."},
   {"Give it to the Awning fitters", "Crews risk losing pay. Lead sails pay 10% more.",
    "Awning fitter: I know that batch. We paid for the fuel twice. I'll put the refund into the sail orders.",
    "Awning fitter: The refund came through. They docked it from the tug crews. Did you know they'd do that?"}}}
};
static_assert(sizeof(files) / sizeof(files[0]) == InquiryCount);

// Each lead closes when the next discovery supersedes it. Old saves need no catch-up queue.
inline int Current(int job) {
 if (job == 100) return 3;
 if (job > 20) return -1;
 for (int i = InquiryCount - 1; i >= 0; --i) if (job >= files[i].job) return i;
 return -1;
}
inline const Reply* Chosen(const State& s, int i) {
 if (i < 0 || i >= InquiryCount || !s.inquiry[i]) return nullptr;
 return &files[i].replies[s.inquiry[i] - 1];
}
// The freight run that completes the first line of an order brings the reply.
static_assert(InquiryCount == NPhases);
inline bool Received(const State& s, int i) {
 if (!Chosen(s, i)) return false;
 if (s.phase != i) return s.phase > i;
 for (int k = 0; k < 4; ++k) {
  const double need = Phases[i].need[k].n;
  if (need > 0 && s.given[k] + 1e-6 >= need) return true;
 }
 return false;
}
inline const char* Update(const State& s, int i) {
 if (Received(s, i)) return Chosen(s, i)->later;
 return "Deliver the full amount of any one charter material. The freighter will bring back a reply.";
}
inline const char* Context(const State& s, int i, int opener) {
 if (i == 0) return opener == 2
   ? "I heard her cut the line. I used to carry a spare blade because she was always borrowing mine."
   : "I heard you let go when she asked. I stopped the recording there. I'll listen to the rest tomorrow.";
 if (i == 1 && s.inquiry[0] == 1) return "The recorder picked up a pump. You found the pipe it was hooked to.";
 if (i == 1 && s.inquiry[0] == 2) return "I showed Ivo your picture of the pipe. He asked for the customs slip back.";
 if (i == 2 && s.inquiry[1] == 1) return "Thanks for keeping my name out of the register. I can still get into the sample room.";
 if (i == 2 && s.inquiry[1] == 2) return "Your request went round the office. Mahto wants a witness for the test. I've called the night nurse.";
 if (i == 3 && s.inquiry[2] == 1) return "The nurse recognised Gunnel in the crew picture. Gunnel made her enter the delivery in the clinic books.";
 if (i == 3 && s.inquiry[2] == 2) return "Mahto says the tin came back the day Gunnel booked passage home. She left the claim blank.";
 return "";
}
inline bool Answer(State& s, int job, int i, int way) {
 if (i < 0 || i >= InquiryCount || i != Current(job) || s.inquiry[i] || s.water || way < 1 || way > 2) return false;
 s.inquiry[i] = way;
 switch (i) {
  case 0: s.store[int(way == 1 ? Item::Frame : Item::Circuit)] += 2; break;
  case 1: if (way == 1) s.store[int(Item::Motor)] += 2; else Earn(s, 18000); break;
  case 2:
   if (way == 1) { s.store[int(Item::Frame)] += 3; s.store[int(Item::Motor)]++; }
   else s.store[int(Item::Magnet)] += 4;
   break;
  // The final choice affects future contracts or sail launches.
 }
 return true;
}
inline const char* After(const State& s) {
 if (!s.water || !s.inquiry[3]) return "";
 static constexpr const char* letters[2][3] = {
  {"Ivo: Birgitta wants our weights checked against the mains. She picked me to hold the bucket under the valve.",
   "Ivo: I've filled in the first order for the sail works. I had to put a zero in the clinic column.",
   "Ivo: Mahto agreed to bring the meter book down every Friday. We can do the sums on the wall."},
  {"Awning fitter: We sent the clinic a copy of the fuel bill. This time they know how much water to expect.",
   "Awning fitter: I put Gunnel's name on the first drum we set aside for fourteen.",
   "Awning fitter: Mahto wants a receipt for every drum. I sent him the two bills for six."}
 };
 return letters[s.inquiry[3] - 1][s.water - 1];
}
}
