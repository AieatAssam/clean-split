#include "../Game/Source/Overburden/Rules/Inquiry.h"
static void InquiryTests() {
 using namespace ob::inquiry;
 CHECK(Current(7) == -1 && Current(99) == -1 && Current(100) == 3);
 State other;
 CHECK(std::string(Context(other, 0, 1)) != Context(other, 0, 2));
 for (int i = 0; i < InquiryCount; ++i) {
  State a;
  a.phase = i;
  CHECK(!Received(a, i));
  CHECK(Answer(a, files[i].job, i, 1));
  const auto part = Phases[i].need[0];
  a.store[int(part.item)] += part.n;
  CHECK(Give(a, 0, part.n / 2) && !Received(a, i));
  CHECK(Give(a, 0, part.n / 2) && Received(a, i));
  State b;
  CHECK(LoadState(b, Save(a)) && Received(b, i));
  for (int k = 1; k < 4; ++k) {
   const auto q = Phases[i].need[k];
   if (q.n > 0) { b.store[int(q.item)] += q.n; CHECK(Give(b, k, q.n)); }
  }
  CHECK(Advance(b) && Received(b, i));
  if (i + 1 < InquiryCount) {
   CHECK(!Answer(b, files[i + 1].job, i, 2));
   const std::string first = Context(b, i + 1, 1);
   b.inquiry[i] = 2;
   CHECK(!first.empty() && first != Context(b, i + 1, 1));
  }
 }
 for (int mask = 0; mask < 16; ++mask) {
  State s;
  s.split = true;
  for (int i = 0; i < InquiryCount; ++i) {
   const int job = files[i].job, way = 1 + ((mask >> i) & 1);
   CHECK(Current(job) == i && !Chosen(s, i));
   CHECK(!Answer(s, job - 1, i, way) && !Answer(s, job, i, 3));
   const auto before = s;
   CHECK(Answer(s, job, i, way));
   CHECK(Chosen(s, i) == &files[i].replies[way - 1]);
   if (i == 0) CHECK(s.store[int(way == 1 ? Item::Frame : Item::Circuit)] == 2);
   if (i == 1 && way == 1) CHECK(s.store[int(Item::Motor)] == 2);
   if (i == 1 && way == 2) CHECK(s.cash == before.cash + TakeHome(before, 18000));
   if (i == 2 && way == 1) {
    CHECK(s.store[int(Item::Frame)] == before.store[int(Item::Frame)] + 3);
    CHECK(s.store[int(Item::Motor)] == before.store[int(Item::Motor)] + 1);
   }
   if (i == 2 && way == 2) CHECK(s.store[int(Item::Magnet)] == 4);
   const auto saved = Save(s);
   State restored;
   CHECK(LoadState(restored, saved));
   CHECK(!Answer(restored, job, i, 3 - way) && Save(restored) == saved);
   s = restored;
  }
  CHECK(!*After(s));
  for (int holder = 1; holder <= 3; ++holder) {
   State a = s, b = s;
   b.inquiry.fill(0);
   Settle_(a, holder); Settle_(b, holder);
   CHECK(*After(a) && !*After(b) && !Answer(b, 100, 3, 1));
   CHECK(std::abs(SailReward(a) - SailReward(b) * (s.inquiry[3] == 2 ? 1.1 : 1.)) < 1e-6);
   a.board.clear(); b.board.clear(); Post(a); Post(b);
   CHECK(!a.board.empty() && a.board.size() == b.board.size());
   for (size_t k = 0; k < a.board.size(); ++k) {
    CHECK(a.board[k].item == b.board[k].item);
    CHECK(std::abs(a.board[k].reward - b.board[k].reward * (s.inquiry[3] == 1 ? 1.1 : 1.)) <= 53);
   }
  }
 }
 State clean;
 auto old = Save(clean);
 CHECK(old.find("inquiry") == std::string::npos && LoadState(clean, old));
 for (auto invalid : {"inquiry -1 1\n", "inquiry 0 3\n", "inquiry 4 2\n", "inquiry 1 2\ninquiry 1 1\n"})
  CHECK(!LoadState(clean, old.substr(0, old.find("end\n")) + invalid + "end\n"));
}
