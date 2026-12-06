#pragma once

#include "CoreMinimal.h"
#include "GameFramework/GameModeBase.h"
#include "GameFramework/HUD.h"
#include "GameFramework/Pawn.h"
#include "RoomSurvey.generated.h"

class UCameraComponent;
class USphereComponent;
class UPrimitiveComponent;
class UTexture2D;
class SWidget;

enum class ERoomLayer : uint8 { Carbon, Lidar, Gaussian };

struct FRoomSignalOrigin
{
    FVector Position = FVector::ZeroVector;
    bool bFitted = false;
};

struct FRoomGaussian
{
    FVector Position;
    FColor Color;
};

struct FRadioPoint
{
    int32 Signal;
    FVector Position;
    double Dbm;
};

struct FRoomPersonFrame
{
    double Seconds = 0;
    TArray<TPair<FVector, FColor>> Points;
};

struct FSurveyCameraFrame
{
    double Seconds;
    FVector Position;
    FQuat Rotation;
    int32 Gaussians;
    int32 Readings;
    int32 Origins;
    TArray<FVector> Pins;
};

UCLASS()
class ARoomDrone : public APawn
{
    GENERATED_BODY()
public:
    ARoomDrone();
    virtual void Tick(float DeltaSeconds) override;
    void EnableVisionPilot(bool bTest);
    FString VisionStatus() const;
    void EnableScentPilot(int32 Signal, bool bFrozen);
    bool EnableMovingBeacon(bool bTest);
    bool IsScentPilot() const { return ScentSignal > 0; }
    bool HasMovingBeacon() const { return bMovingBeacon; }
    bool UsesFlyAxes() const { return !FlyLeftWeights.IsEmpty(); }
    bool LoadWalkthrough(const FString& Path, double FloorHeight);
    bool HasWalkthrough() const { return !SurveyCamera.IsEmpty(); }
    FString WalkthroughStatus() const;
private:
    void TickWalkthrough(float DeltaSeconds, APlayerController& PC);
    TArray<FSurveyCameraFrame> SurveyCamera;
    FString WalkthroughCaptureDir;
    double WalkthroughTime = 0;
    double WalkthroughTravel = 0;
    int32 WalkthroughIndex = 0;
    int32 WalkthroughCaptureIndex = 0;
    void TickVision(float DeltaSeconds, APlayerController& PC);
    void TickBeaconInputs(float DeltaSeconds, FVector Previous);
    double ScentTurn(double Heading, FVector Position);
    int32 ScentSignal = 0;
    bool bFrozenScent = false;
    bool bMovingBeacon = false;
    bool bBeaconOverview = false;
    FVector BeaconStart, BeaconEnd, BeaconPosition;
    TArray<FVector> AversiveBeacons;
    FVector BeaconObserverStart;
    TArray<double> AversiveInputs;
    int32 StressLeftCount = 0, StressRightCount = 0;
    bool bFlyCollisionBlocked = false;
    TArray<double> FlyLeftWeights, FlyRightWeights;
    TOptional<FVector2D> FlyNeutral;
    FVector2D FlyAxes = FVector2D::ZeroVector;
    bool bFlyZeroActivity = false;
    double TargetInput = 0;
    double BeaconTime = 0;
    double NextBeaconSample = 0;
    bool bSampledScent = false;
    double NextScentSample = 0;
    TOptional<double> CurrentScent, FrozenScent, FirstField, LastField, PeakField;
    int32 ScentSeen = 0;
    int32 ScentSamples = 0;
    TArray<TPair<FVector2D, double>> ScentTrail;
    bool bVisionPilot = false;
    bool bVisionTest = false;
    float VisionTime = 0;
    float VisionTravel = 0;
    float VisionTurn = 0;
    int32 VisionBlocks = 0;
    FVector VisionStart = FVector::ZeroVector;
    double LeftClearance = 0;
    double ForwardClearance = 0;
    double RightClearance = 0;
    float TurnDirection = 1;
    UPROPERTY()
    TObjectPtr<UCameraComponent> Camera;
};

UCLASS()
class ARoomSurveyHUD : public AHUD
{
    GENERATED_BODY()
public:
    virtual void DrawHUD() override;
private:
    void DrawRoomLayers(const class ARoomSurveyMode& Mode);
    void DrawGaussianLayer(const TArray<FRoomGaussian>& Gaussians);
    UPROPERTY(Transient)
    TObjectPtr<UTexture2D> GaussianTexture;
};

UCLASS()
class ARoomSurveyMode : public AGameModeBase
{
    GENERATED_BODY()
public:
    ARoomSurveyMode();
    virtual void StartPlay() override;
    virtual void Tick(float DeltaSeconds) override;
    TArray<TPair<int32, double>> SampleRadio(FVector Position) const;
    TOptional<double> SampleSignal(FVector Position, int32 Signal) const;
    FString Status;
    bool HasLayers() const { return bLayerMode; }
    bool IsLayerMenuOpen() const { return LayerMenu.IsValid(); }
    bool HasGaussians() const { return !Gaussians.IsEmpty(); }
    ERoomLayer GetLayer() const { return Layer; }
    const TArray<FRoomGaussian>& GetGaussians() const { return Gaussians; }
    const FRoomSignalOrigin* GetTargetOrigin() const { return LayerOrigins.Find(LayerTarget); }
    int32 GetTarget() const { return LayerTarget; }
    int32 GetPillarCount() const { return LayerOrigins.Num() - (GetTargetOrigin() != nullptr); }
    double GetPheromoneAge() const;
    void SetLayer(ERoomLayer NewLayer);
    bool SetLayerTarget(int32 NewTarget);
    void StepLayerTarget(int32 Direction);
    void ToggleLayerMenu();
    virtual void EndPlay(const EEndPlayReason::Type EndPlayReason) override;
private:
    void InitializeLayers(const FString& GaussianPath, double FloorHeight);
    void TickLayers();
    bool bLayerMode = false;
    ERoomLayer Layer = ERoomLayer::Carbon;
    int32 LayerTarget = 25;
    double PheromoneStarted = 0;
    FString LayerProofDir;
    int32 LayerProofStep = 0;
    TMap<int32, FRoomSignalOrigin> LayerOrigins;
    TArray<int32> LayerIds;
    TArray<FRoomGaussian> Gaussians;
    TSharedPtr<SWidget> LayerMenu;
    UPROPERTY(Transient)
    TObjectPtr<UPrimitiveComponent> LayerMesh;
    TArray<FRadioPoint> Readings;
    void LoadPeople();
    TArray<FRoomPersonFrame> People;
    double PeopleTime = 0;
};
