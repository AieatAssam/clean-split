// The named rocks. Included by Data.h, which defines NamedDef, Twist and Measure. Rows are saved by position: only ever append. The one idea behind each rock is in Named.md, never in the game.
#pragma once
namespace ob {
constexpr NamedDef Named[] = {
 // the Shoals
 {"lunch_table", "The Lunch Table", "Two crews stopped here to eat and raced each other for the bill. The losers picked up after every cut.", 0, Rock::Rubble, 13, 60, Item::Rock, 0, Twist::Plain, Measure::Pace, 10},
 {"fridge", "The Fridge", "A crew kept their food in the shaft for two years. Then somebody warmed the door and went to look for his hammer.", 0, Rock::Icy, 14, 60, Item::Ammonia, 5, Twist::Creeping, Measure::Share, 90},
 {"slow_bertil", "Slow Bertil", "Bertil let his cutter go stone cold before every cut, and people laughed. He took home more of this rock than they did.", 0, Rock::Monolith, 10, 50, Item::Chromite, 4, Twist::Leaking, Measure::Share, 70},
 {"early_bus", "The Early Bus", "The boat back to the yard was leaving, and Soren still got his copper out. He never touched the rest.", 0, Rock::Metal, 11, 90, Item::Sulfide, 12, Twist::Clock, Measure::Vein, 83},
 {"phulmanis_chalk", "Phulmani's Chalk", "Knocking on it tells you nothing. Phulmani Oraon chalked her gauge at every good cut, and by noon she was letting go at the thickest chalk.", 0, Rock::Rubble, 15, 70, Item::RareEarth, 1.5, Twist::Deaf, Measure::Run, 12},
 {"dentist", "The Dentist", "He would tap on a tooth until you fell asleep in the chair. Nobody ever said he pulled the wrong one.", 0, Rock::Hollow, 12, 48, Item::Sulfide, 4, Twist::Narrow, Measure::Run, 12},
 // the Drift
 {"bholas_kettle", "Bhola's Kettle", "Every cut pushed Bhola Marandi a little further off. By lunch he was cutting at the end of his reach and blaming the lens.", 1, Rock::Icy, 15, 70, Item::Ammonia, 6, Twist::Plain, Measure::Share, 90},
 {"kents_mistake", "Kent's Mistake", "Kent Johansson knocked three times and heard what he wanted. He is still paying for the other boat.", 1, Rock::Hollow, 12, 48, Item::PgmOre, 3, Twist::Liar, Measure::Vein, 95},
 {"one_more_marit", "One More, Marit", "Let go the moment you are sure and it goes off like a plate on a stone floor. Marit Huuva used to be sure, and then count one more.", 1, Rock::Spinner, 9, 55, Item::RareEarth, 2.5, Twist::Brittle, Measure::Vein, 95},
 {"stove", "The Stove", "It cooks the cutter whatever it gives you for it. The Rojas sisters decided it might as well give them slabs, and borrowed a Heron.", 1, Rock::Monolith, 14, 110, Item::Chromite, 6, Twist::Hot, Measure::Pace, 14},
 {"coffee_break", "Coffee Break", "The cutter gives up before the rock does, and by the time you have drunk your coffee it has gone back to sleep. Phulmani says buy a longer lens.", 1, Rock::Metal, 12, 80, Item::PgmOre, 2, Twist::Leaking, Measure::Share, 70},
 {"bucket", "The Bucket", "Rest for a moment and all you put in has run out again. Rosa does her knocking first, and then she does not stop for anybody.", 1, Rock::Spinner, 9, 60, Item::RareEarth, 2, Twist::Leaking, Measure::Pace, 23},
 // the Shade
 {"late_for_church", "Late for Church", "It wanders while you warm it, and is usually home again in time. The record belongs to a man late for his own wedding, who never stopped to check.", 2, Rock::Icy, 13, 70, Item::Ammonia, 6, Twist::Drifting, Measure::Pace, 34},
 {"cat_door", "The Cat Door", "Nothing bigger than a Wren will fit between the horns of it. Kiran Tudu had a second beam bolted to his, and a queue behind him.", 2, Rock::Spinner, 9, 60, Item::RareEarth, 2, Twist::SmallHands, Measure::Pace, 15},
 {"landlord", "The Landlord", "You will not hear a thing through the door. Try the handle, and next time try it a little harder.", 2, Rock::Monolith, 11, 60, Item::RareEarth, 3, Twist::Deaf, Measure::Share, 95},
 {"taxi", "The Taxi", "The meter runs from the first cut. Nils Huuva sat outside knocking for an hour, and his crew thought he had lost his nerve.", 2, Rock::Hollow, 15, 120, Item::PgmOre, 2.5, Twist::Clock, Measure::Share, 70},
 {"half_a_loaf", "Half a Loaf", "There is not much of it. The crew with two arms went home after four cuts. The old man in the Wren was still there at supper.", 2, Rock::Metal, 8, 32, Item::Chromite, 4, Twist::Plain, Measure::Run, 11},
 {"apprentice", "The Apprentice", "They send you here, you burst it, and the old hands laugh. They do not say how much ordinary ice they cut before they tried it.", 2, Rock::Icy, 14, 70, Item::Ammonia, 6, Twist::Narrow, Measure::Run, 26},
 // the Deep Field
 {"two_addresses", "Two Addresses", "Luis Mamani reported the split point in two places and was told to make up his mind. He had knocked before the heat and again after it.", 3, Rock::Hollow, 14, 60, Item::RareEarth, 3, Twist::Drifting, Measure::Share, 95},
 {"hot_soup", "Hot Soup", "It cooks the cutter twice over before it parts. Rosa did it with a coolant slug in her teeth and two more in her glove, she says.", 3, Rock::Metal, 12, 80, Item::PgmOre, 4, Twist::Hot, Measure::Pace, 28},
 {"getaway", "The Getaway", "Ten tonnes, as fast as you dare. The crew with the record were already leaving when it went up behind them.", 3, Rock::Rubble, 16, 90, Item::Presolar, .3, Twist::OneChance, Measure::Pace, 17},
 {"down_payment", "The Down Payment", "All the crystal is under the first few cuts. Hembrom spent a relief charge on each of them. He left the rest standing and bought a flat.", 3, Rock::Monolith, 12, 90, Item::Lonsdaleite, .4, Twist::Narrow, Measure::Vein, 95},
 {"cowards_rock", "Coward's Rock", "One burst and it comes apart for good. The brave have a very short list of records here.", 3, Rock::Monolith, 10, 100, Item::Lonsdaleite, .3, Twist::OneChance, Measure::Share, 90},
 {"sock", "The Sock", "A Wren came back from here with an empty hold, and the whole yard was kind about it. What she had found was in a sock.", 3, Rock::Hollow, 10, 40, Item::Icosahedrite, .08, Twist::SmallHands, Measure::Vein, 97},
};
}  // namespace ob
