using UnrealBuildTool;

public class RoomScentSimTarget : TargetRules
{
    public RoomScentSimTarget(TargetInfo Target) : base(Target)
    {
        Type = TargetType.Game;
        DefaultBuildSettings = BuildSettingsVersion.Latest;
        IncludeOrderVersion = EngineIncludeOrderVersion.Latest;
        ExtraModuleNames.Add("RoomScentSim");
    }
}
