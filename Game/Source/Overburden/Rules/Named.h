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
 // the Shoals, once more
 {"second_breakfast", "Second Breakfast", "The crew ate, cut it, and were hungry again. They wrote the time on the hull in egg.", 0, Rock::Icy, 13, 70, Item::Ammonia, 5, Twist::Hot, Measure::Pace, 15},
 {"bent_nail", "The Bent Nail", "Marit hit it straight ten times and it still came out crooked. Every cut leaves less of it to aim at.", 0, Rock::Rubble, 12, 60, Item::Sulfide, 4, Twist::Closing, Measure::Run, 10},
 {"cold_tea", "Cold Tea", "Every cut takes longer than the last. The kettle had been round three times.", 0, Rock::Metal, 11, 60, Item::Sulfide, 5, Twist::Slowing, Measure::Share, 70},
 {"left_glove", "The Left Glove", "Somebody let go to look for it. The strain did not wait for him.", 0, Rock::Monolith, 11, 50, Item::Chromite, 4, Twist::Creeping, Measure::Run, 8},
 {"ladder", "The Ladder", "It goes up and down while you warm it. Climb with it, says Kiran, and get off at the top.", 0, Rock::Rubble, 14, 70, Item::Ammonia, 4, Twist::Drifting, Measure::Share, 85},
 {"neighbour", "The Neighbour", "He says there is nothing in it. He has said so four times without being asked.", 0, Rock::Hollow, 12, 50, Item::Sulfide, 5, Twist::Liar, Measure::Vein, 90},
 // the Drift, once more
 {"long_queue", "The Long Queue", "The first cut is free, they say. The tenth one you have to stand in line for.", 1, Rock::Monolith, 13, 90, Item::Chromite, 6, Twist::Slowing, Measure::Pace, 10},
 {"soap", "The Soap", "You have it, and then you have less of it. Soren held on for eleven.", 1, Rock::Icy, 14, 70, Item::Ammonia, 6, Twist::Closing, Measure::Run, 11},
 {"tin_roof", "The Tin Roof", "It rings for a minute after every knock. Nobody has heard a true note out of it.", 1, Rock::Metal, 12, 70, Item::PgmOre, 2, Twist::Deaf, Measure::Share, 80},
 {"short_fuse", "Short Fuse", "Bhola let go early, to be on the safe side. That was the wrong side.", 1, Rock::Rubble, 13, 70, Item::RareEarth, 1.5, Twist::Brittle, Measure::Share, 85},
 {"wedding_cake", "The Wedding Cake", "One slice each and no crumbs, said the bride. One burst and the party is over.", 1, Rock::Hollow, 12, 50, Item::PgmOre, 2, Twist::OneChance, Measure::Run, 8},
 {"merry_go_round", "The Merry-go-round", "It has gone round for longer than there have been people. You have six minutes.", 1, Rock::Spinner, 11, 80, Item::RareEarth, 2, Twist::Clock, Measure::Vein, 80},
 // the Shade, once more
 {"candle", "The Candle", "There is less to see by after every cut. Finish before it goes out.", 2, Rock::Monolith, 12, 70, Item::RareEarth, 3, Twist::Closing, Measure::Share, 70},
 {"deep_drawer", "The Deep Drawer", "You can reach the back if your ship is small and your patience is not.", 2, Rock::Hollow, 10, 45, Item::PgmOre, 2.5, Twist::SmallHands, Measure::Vein, 90},
 {"old_dog", "The Old Dog", "It gets up a little slower each time you ask. It does get up.", 2, Rock::Icy, 14, 80, Item::Ammonia, 6, Twist::Slowing, Measure::Share, 85},
 {"frying_pan", "The Frying Pan", "Two cuts and the tool is red. Nils cooked an egg on it, and will tell you so.", 2, Rock::Rubble, 14, 80, Item::RareEarth, 2, Twist::Hot, Measure::Run, 14},
 {"whisper", "The Whisper", "It parts so quietly that you go on heating. That is how most of it was lost.", 2, Rock::Metal, 11, 70, Item::PgmOre, 3, Twist::Narrow, Measure::Share, 70},
 {"wet_match", "The Wet Match", "It is nearly there, and you look away, and it is not nearly there.", 2, Rock::Hollow, 12, 60, Item::RareEarth, 2.5, Twist::Leaking, Measure::Run, 10},
 // the Deep Field, once more
 {"lost_ticket", "The Lost Ticket", "Six minutes, and most of them go on finding the place again.", 3, Rock::Spinner, 12, 100, Item::Presolar, .3, Twist::Clock, Measure::Pace, 15},
 {"house_of_cards", "House of Cards", "Each one you take makes the next one worse. Phulmani took thirteen and walked away.", 3, Rock::Rubble, 15, 80, Item::Presolar, .3, Twist::Closing, Measure::Run, 13},
 {"night_shift", "The Night Shift", "It begins easily. By the end you will have forgotten what you came for.", 3, Rock::Metal, 13, 100, Item::Lonsdaleite, .3, Twist::Slowing, Measure::Share, 70},
 {"two_faces", "Two Faces", "Three knocks for the one, and then it shows you the other.", 3, Rock::Monolith, 12, 80, Item::Lonsdaleite, .4, Twist::Liar, Measure::Run, 10},
 {"ice_house", "The Ice House", "Let go early and you will be picking it out of the vents for a week.", 3, Rock::Icy, 15, 90, Item::Presolar, .4, Twist::Brittle, Measure::Pace, 22},
 {"last_orders", "Last Orders", "Nobody has a record here worth the name. One burst and they put the chairs up.", 3, Rock::Spinner, 12, 80, Item::Icosahedrite, .08, Twist::OneChance, Measure::Vein, 80},
};
}  // namespace ob
