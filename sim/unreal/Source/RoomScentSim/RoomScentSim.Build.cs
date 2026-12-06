using UnrealBuildTool;

public class RoomScentSim : ModuleRules
{
    public RoomScentSim(ReadOnlyTargetRules Target) : base(Target)
    {
        PCHUsage = PCHUsageMode.UseExplicitOrSharedPCHs;
        PublicDependencyModuleNames.AddRange(new [] { "Core", "CoreUObject", "Engine", "InputCore", "Json", "ProceduralMeshComponent" });
        PrivateDependencyModuleNames.AddRange(new [] { "Slate", "SlateCore" });
    }
}
