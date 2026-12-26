using UnrealBuildTool;
public class Overburden : ModuleRules
{
	public Overburden(ReadOnlyTargetRules Target) : base(Target)
	{
		PCHUsage = PCHUsageMode.UseExplicitOrSharedPCHs;
		PublicDependencyModuleNames.AddRange(new string[] { "Core", "CoreUObject", "Engine", "InputCore", "EnhancedInput", "Slate", "SlateCore", "PhysicsCore", "GeometryCore", "GeometryFramework", "RenderCore", "RHI", "ApplicationCore", "AssetRegistry" });
	}
}
