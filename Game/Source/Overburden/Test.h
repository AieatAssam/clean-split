// Test pilot: "-OreTest" plays one whole cycle with the same orders a player gives, saves pictures and checks the results.
#pragma once
class AOreGameMode; class AOrePawn;
void StartTest(AOreGameMode* G, AOrePawn* P); void RunTest(float Dt); void StartDrive(AOreGameMode* G, AOrePawn* P); void RunDrive(float Dt);
