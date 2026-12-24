// Shop texts for the later hulls, and what Rosa says when each first stands at the yard. Plain C++, no Unreal types.
#pragma once
namespace ob::words {
struct HullText { const char* name; const char* shop; const char* use; const char* id; const char* rosa; };  // order: Hull_ from Auk on. shop: the row. use: the page with the ship turning on it
constexpr HullText Hulls_[5] = {
 {"Auk", "Clamps on to a monolith and splits it with wedges.",
  "She has five wedges and one hammer, so four of the wedges are always waiting. Drive them level and a whole block comes away. Let one run ahead and the rock goes where it likes.",
  "R30", "That is the Auk. Five wedges and one hammer. Keep them level. You will hear her groan when one gets ahead."},
 {"Tern", "Long range. Sells surveys as well as ore.",
  "She is quick on the long legs, and one knock tells her what the Wren gets from two. You can sell what she hears, and then somebody else has to dig it. Do not buy her for the hold.",
  "R31", "That is the Tern. She goes further than anybody will come to fetch you. I have put a week of food in the locker."},
 {"Pelican", "Bags the vapour that other ships lose.",
  "She holds a bag over the cut. What would have pushed you off the rock goes into a tank, and she burns it on the way home. If the rock bursts, so does the bag.",
  "R32", "The Pelican. The bag fills fastest just before the ice lets go. Everybody waits for a bit more, and then I buy another bag."},
 {"Albatross", "A factory that flies. Your other ships dock with her.",
  "She carries a deck of machines, and berths for the smaller hulls. She does not go up to a rock. She waits near it, and you go across in something that can turn round.",
  "R33", "That is the Albatross. She covers the pad and most of my window. The small boats will be docking with you now."},
 {"Roc", "Takes a small asteroid whole.",
  "The bow opens and the rock goes in. The cutting is done inside with the doors shut, so nothing drifts off. She needs a good while to stop, so start early.",
  "R34", "I have no pad for the Roc. She can stand off out there. Look behind you before you turn her. People live there."}};
}  // namespace ob::words
