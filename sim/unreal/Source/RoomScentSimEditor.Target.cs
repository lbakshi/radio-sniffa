using UnrealBuildTool;

public class RoomScentSimEditorTarget : TargetRules
{
    public RoomScentSimEditorTarget(TargetInfo Target) : base(Target)
    {
        Type = TargetType.Editor;
        DefaultBuildSettings = BuildSettingsVersion.Latest;
        IncludeOrderVersion = EngineIncludeOrderVersion.Latest;
        ExtraModuleNames.Add("RoomScentSim");
    }
}
