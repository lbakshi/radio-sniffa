#include "RoomSurvey.h"

#include "Camera/CameraComponent.h"
#include "Components/BoxComponent.h"
#include "Components/DirectionalLightComponent.h"
#include "Components/PointLightComponent.h"
#include "Components/SphereComponent.h"
#include "Components/StaticMeshComponent.h"
#include "Components/TextRenderComponent.h"
#include "DrawDebugHelpers.h"
#include "Dom/JsonObject.h"
#include "Engine/DirectionalLight.h"
#include "UnrealClient.h"
#include "Engine/PointLight.h"
#include "GameFramework/PlayerController.h"
#include "Math/RotationMatrix.h"
#include "Misc/CommandLine.h"
#include "Misc/FileHelper.h"
#include "Misc/Parse.h"
#include "Misc/Paths.h"
#include "Modules/ModuleManager.h"
#include "Serialization/JsonSerializer.h"
#include "ProceduralMeshComponent.h"
#include "Materials/MaterialInterface.h"

IMPLEMENT_PRIMARY_GAME_MODULE(FDefaultGameModuleImpl, RoomScentSim, "RoomScentSim");

namespace
{
    FVector UnrealPosition(double X, double Y, double Z)
    {
        // The same basis applies to geometry, radio samples, and fitted source positions.
        return FVector(X, Z, Y) * 100.0;
    }

    bool Numbers(const FJsonObject& Object, const TCHAR* Field, int32 Count, TArray<double>& Out)
    {
        const TArray<TSharedPtr<FJsonValue>>* Values = nullptr;
        if (!Object.TryGetArrayField(Field, Values) || Values->Num() != Count)
        {
            return false;
        }
        Out.Reset(Count);
        for (const auto& Value : *Values)
        {
            double Number = 0;
            if (!Value->TryGetNumber(Number) || !FMath::IsFinite(Number))
            {
                return false;
            }
            Out.Add(Number);
        }
        return true;
    }

    const TArray<TSharedPtr<FJsonValue>>& Items(const FJsonObject& Object, const TCHAR* Field)
    {
        static const TArray<TSharedPtr<FJsonValue>> Empty;
        const TArray<TSharedPtr<FJsonValue>>* Values = nullptr;
        return Object.TryGetArrayField(Field, Values) ? *Values : Empty;
    }

    void AddBox(UWorld& World, UStaticMesh& Cube, const FVector Position,
                const FRotator Rotation, const FVector Dimensions, bool bVisible, bool bCollision)
    {
        auto* Actor = World.SpawnActor<AActor>();
        auto* Collider = NewObject<UBoxComponent>(Actor);
        Actor->SetRootComponent(Collider);
        Collider->InitBoxExtent(Dimensions / 2);
        Collider->SetCollisionProfileName(bCollision ? TEXT("BlockAll") : TEXT("NoCollision"));
        Collider->RegisterComponent();
        Actor->SetActorLocationAndRotation(Position, Rotation);

        if (!bVisible) { return; }
        auto* Mesh = NewObject<UStaticMeshComponent>(Actor);
        Mesh->SetupAttachment(Collider);
        Mesh->SetStaticMesh(&Cube);
        Mesh->SetRelativeScale3D(Dimensions / 100.0);
        Mesh->SetCollisionEnabled(ECollisionEnabled::NoCollision);
        Mesh->RegisterComponent();
    }

    bool AddRebuiltMesh(UWorld& World, bool bCollisionOnly = false, UPrimitiveComponent** Visual = nullptr)
    {
        FString Path;
        const TCHAR* Flag = bCollisionOnly ? TEXT("RoomLidarCollision=") : TEXT("RoomRebuiltMesh=");
        if (!FParse::Value(FCommandLine::Get(), Flag, Path)) { return false; }
        TArray<uint8> Bytes;
        if (IFileManager::Get().FileSize(*Path) > 200 * 1024 * 1024 ||
            !FFileHelper::LoadFileToArray(Bytes, *Path) || Bytes.Num() < 12 ||
            FMemory::Memcmp(Bytes.GetData(), "RSM1", 4) != 0)
        {
            UE_LOG(LogTemp, Warning, TEXT("Could not read rebuilt room mesh."));
            return false;
        }
        uint32 VertexCount, IndexCount;
        FMemory::Memcpy(&VertexCount, Bytes.GetData() + 4, 4);
        FMemory::Memcpy(&IndexCount, Bytes.GetData() + 8, 4);
        const int64 IndexStart = 12 + int64(VertexCount) * 12;
        const int64 ColorStart = IndexStart + int64(IndexCount) * 4;
        if (VertexCount == 0 || IndexCount == 0 || IndexCount % 3 != 0 ||
            ColorStart + int64(VertexCount) * 3 != Bytes.Num())
        {
            UE_LOG(LogTemp, Warning, TEXT("Rebuilt room mesh buffers have invalid sizes."));
            return false;
        }
        TArray<FVector> Vertices;
        TArray<int32> Indices;
        TArray<FColor> Colors;
        Vertices.Reserve(VertexCount);
        Colors.Reserve(VertexCount);
        Indices.Reserve(IndexCount);
        for (uint32 Index = 0; Index < VertexCount; ++Index)
        {
            float P[3];
            FMemory::Memcpy(P, Bytes.GetData() + 12 + int64(Index) * 12, sizeof(P));
            if (!FMath::IsFinite(P[0]) || !FMath::IsFinite(P[1]) || !FMath::IsFinite(P[2])) { return false; }
            Vertices.Add(UnrealPosition(P[0], P[1], P[2]));
            const auto* Color = Bytes.GetData() + ColorStart + int64(Index) * 3;
            Colors.Emplace(Color[0], Color[1], Color[2]);
        }
        for (uint32 I = 0; I < IndexCount; ++I)
        {
            uint32 Index;
            FMemory::Memcpy(&Index, Bytes.GetData() + IndexStart + int64(I) * 4, 4);
            if (Index >= VertexCount) { return false; }
            Indices.Add(Index);
        }
        // Both faces are visible even when the scanned surface normals have inconsistent orientation.
        Indices.Reserve(IndexCount * 2);
        for (uint32 I = 0; I < IndexCount; I += 3)
        {
            const int32 A = Indices[I], B = Indices[I + 1], C = Indices[I + 2];
            Indices.Add(A);
            Indices.Add(C);
            Indices.Add(B);
        }
        UMaterialInterface* Material = bCollisionOnly ? nullptr : LoadObject<UMaterialInterface>(nullptr,
            TEXT("/Engine/EngineDebugMaterials/VertexColorViewMode_ColorOnly.VertexColorViewMode_ColorOnly"));
        if (!bCollisionOnly && !Material) { return false; }
        auto* Actor = World.SpawnActor<AActor>();
        auto* Mesh = NewObject<UProceduralMeshComponent>(Actor);
        Actor->SetRootComponent(Mesh);
        Mesh->bUseComplexAsSimpleCollision = bCollisionOnly;
        Mesh->SetCollisionProfileName(bCollisionOnly ? TEXT("BlockAll") : TEXT("NoCollision"));
        Mesh->SetVisibility(!bCollisionOnly);
        if (Material) { Mesh->SetMaterial(0, Material); }
        Mesh->RegisterComponent();
        Mesh->CreateMeshSection(0, Vertices, Indices, {}, {}, Colors, {}, bCollisionOnly);
        if (Visual) { *Visual = Mesh; }
        if (bCollisionOnly && FParse::Param(FCommandLine::Get(), TEXT("RoomLidarSmoke")))
        {
            bool bHit = false;
            for (uint32 I = 0; I < IndexCount && !bHit; I += 3 * FMath::Max(1u, IndexCount / 192))
            {
                const FVector A = Vertices[Indices[I]], B = Vertices[Indices[I + 1]], C = Vertices[Indices[I + 2]];
                const FVector Normal = FVector::CrossProduct(B - A, C - A).GetSafeNormal();
                if (Normal.IsNearlyZero()) { continue; }
                const FVector Center = (A + B + C) / 3;
                FHitResult Hit;
                World.SweepSingleByChannel(Hit, Center + Normal * 35, Center - Normal * 35,
                    FQuat::Identity, ECC_Pawn, FCollisionShape::MakeSphere(8));
                bHit = Hit.IsValidBlockingHit() && Hit.GetComponent() == Mesh;
            }
            UE_LOG(LogTemp, Display, TEXT("ROOM_LIDAR_COLLISION %s (pawn-channel sphere sweep through measured triangles)"),
                bHit ? TEXT("PASS") : TEXT("FAIL"));
            FPlatformMisc::RequestExitWithStatus(false, bHit ? 0 : 1);
        }
        UE_LOG(LogTemp, Display, TEXT("Room %s: %u vertices, %u scan triangles"),
            bCollisionOnly ? TEXT("LiDAR collision mesh") : TEXT("rebuilt visual mesh"),
            VertexCount, IndexCount / 3);
        return true;
    }

    void AddSource(UWorld& World, FVector Center, int32 Id, double RadiusMeters)
    {
        const FColor Color = FColor::MakeRedToGreenColorFromScalar(
            static_cast<float>((static_cast<uint32>(Id) * 29u) % 100u) / 100.0f);
        DrawDebugCircle(&World, Center, RadiusMeters * 100.0, 64, Color, true, -1, 0, 2.5,
                        FVector::ForwardVector, FVector::RightVector, false);
        DrawDebugSphere(&World, Center + FVector(0, 0, 80), 8, 12, Color, true, -1, 0, 3);
        DrawDebugLine(&World, Center, Center + FVector(0, 0, 80), Color, true, -1, 0, 2);
        if (AActor* Actor = World.SpawnActor<AActor>())
        {
            auto* Label = NewObject<UTextRenderComponent>(Actor);
            Actor->SetRootComponent(Label);
            Label->SetText(FText::FromString(FString::Printf(TEXT("BLE %d · %.1f m fit radius"), Id, RadiusMeters)));
            Label->SetHorizontalAlignment(EHTA_Center);
            Label->SetTextRenderColor(Color);
            Label->SetWorldSize(12);
            Label->SetCollisionEnabled(ECollisionEnabled::NoCollision);
            Label->RegisterComponent();
            Actor->SetActorLocation(Center + FVector(0, 0, 100));
        }
    }
}

ARoomDrone::ARoomDrone()
{
    PrimaryActorTick.bCanEverTick = true;
    auto* Body = CreateDefaultSubobject<USphereComponent>(TEXT("Body"));
    Body->InitSphereRadius(15);
    Body->SetCollisionProfileName(TEXT("Pawn"));
    RootComponent = Body;
    Camera = CreateDefaultSubobject<UCameraComponent>(TEXT("Camera"));
    Camera->SetupAttachment(RootComponent);
    Camera->bUsePawnControlRotation = true;
}

void ARoomDrone::Tick(float DeltaSeconds)
{
    Super::Tick(DeltaSeconds);
    auto* PC = Cast<APlayerController>(Controller);
    if (!PC)
    {
        return;
    }
    if (HasWalkthrough())
    {
        TickWalkthrough(DeltaSeconds, *PC);
        return;
    }
    if (bVisionPilot)
    {
        TickVision(DeltaSeconds, *PC);
        return;
    }
    const auto* Mode = GetWorld()->GetAuthGameMode<ARoomSurveyMode>();
    if (Mode && Mode->IsLayerMenuOpen()) { return; }
    const double LookSensitivity = Mode && Mode->HasLayers() ? 0.32 : 0.12;
    float MouseX = 0, MouseY = 0;
    PC->GetInputMouseDelta(MouseX, MouseY);
    FRotator Look = PC->GetControlRotation().GetNormalized();
    Look.Yaw += MouseX * LookSensitivity;
    Look.Pitch = FMath::Clamp(Look.Pitch - MouseY * LookSensitivity, -85.0, 85.0);
    PC->SetControlRotation(Look);
    const FVector Previous = GetActorLocation();
    const FRotationMatrix Heading(FRotator(0, Look.Yaw, 0));
    const auto Key = [PC](const FKey& Positive, const FKey& Negative)
    {
        return static_cast<int>(PC->IsInputKeyDown(Positive)) - static_cast<int>(PC->IsInputKeyDown(Negative));
    };
    const FVector Direction = Heading.GetScaledAxis(EAxis::X) * Key(EKeys::W, EKeys::S)
        + Heading.GetScaledAxis(EAxis::Y) * Key(EKeys::D, EKeys::A)
        + FVector::UpVector * Key(EKeys::E, EKeys::Q);
    bFlyCollisionBlocked = false;
    if (!Direction.IsNearlyZero())
    {
        AddActorWorldOffset(Direction.GetSafeNormal() * 150.0 * DeltaSeconds, true);
    }
    else if (!FlyLeftWeights.IsEmpty())
    {
        const FVector Velocity = Heading.GetScaledAxis(EAxis::Y) * FlyAxes.X + FVector::UpVector * FlyAxes.Y;
        FHitResult Hit;
        AddActorWorldOffset(Velocity * DeltaSeconds, true, &Hit);
        bFlyCollisionBlocked = Hit.bBlockingHit || Hit.bStartPenetrating;
    }
    if (bMovingBeacon) { TickBeaconInputs(DeltaSeconds, Previous); }
}

bool ARoomDrone::LoadWalkthrough(const FString& Path, double FloorHeight)
{
    FString Json;
    TArray<TSharedPtr<FJsonValue>> Rows;
    if (!FFileHelper::LoadFileToString(Json, *Path) || !FJsonSerializer::Deserialize(TJsonReaderFactory<>::Create(Json), Rows))
    {
        return false;
    }
    TArray<FSurveyCameraFrame> Frames;
    TArray<double> Values;
    for (const auto& Row : Rows)
    {
        const TSharedPtr<FJsonObject>* Object = nullptr;
        if (!Row->TryGetObject(Object) || !Numbers(**Object, TEXT("pose"), 10, Values) ||
            (!Frames.IsEmpty() && Values[0] <= Frames.Last().Seconds))
        {
            return false;
        }
        const FVector Position = UnrealPosition(Values[1], Values[2], Values[3]);
        FRotator Rotation = UnrealPosition(Values[4], Values[5], Values[6]).Rotation();
        Rotation.Pitch = FMath::Clamp(Rotation.Pitch, -52.0, 52.0);
        FSurveyCameraFrame Frame{Values[0], Position, Rotation.Quaternion(), int32(Values[7]), int32(Values[8]), int32(Values[9]), {}};
        for (const auto& Pin : Items(**Object, TEXT("ble")))
        {
            const TSharedPtr<FJsonObject>* Point = nullptr;
            TArray<double> XZ;
            if (Pin->TryGetObject(Point) && Numbers(**Point, TEXT("position"), 2, XZ))
            {
                Frame.Pins.Emplace(XZ[0] * 100, XZ[1] * 100, FloorHeight + 72);
            }
        }
        Frames.Add(MoveTemp(Frame));
    }
    if (Frames.Num() < 2) { return false; }
    SurveyCamera = MoveTemp(Frames);
    SetActorLocation(SurveyCamera[0].Position);
    FParse::Value(FCommandLine::Get(), TEXT("RoomWalkthroughCapture="), WalkthroughCaptureDir);
    UE_LOG(LogTemp, Display, TEXT("ROOM_WALKTHROUGH loaded %d recorded camera poses"), SurveyCamera.Num());
    return true;
}

void ARoomDrone::TickWalkthrough(float DeltaSeconds, APlayerController& PC)
{
    constexpr double Speed = 5.0;
    const double ScanTime = FMath::Min(SurveyCamera[0].Seconds + WalkthroughTime * Speed, SurveyCamera.Last().Seconds);
    while (WalkthroughIndex + 1 < SurveyCamera.Num() - 1 && SurveyCamera[WalkthroughIndex + 1].Seconds <= ScanTime)
    {
        ++WalkthroughIndex;
    }
    const auto& A = SurveyCamera[WalkthroughIndex];
    const auto& B = SurveyCamera[WalkthroughIndex + 1];
    const double Alpha = (ScanTime - A.Seconds) / (B.Seconds - A.Seconds);
    const FVector Position = FMath::Lerp(A.Position, B.Position, Alpha);
    WalkthroughTravel += FVector::Distance(Position, GetActorLocation());
    SetActorLocation(Position);
    PC.SetControlRotation(FQuat::Slerp(A.Rotation, B.Rotation, Alpha).Rotator());
    for (const FVector& Pin : A.Pins)
    {
        DrawDebugSphere(GetWorld(), Pin, 9, 12, FColor(255, 162, 80), false, 0, 0, 2);
    }

    if (!WalkthroughCaptureDir.IsEmpty() && WalkthroughTime * 8 >= WalkthroughCaptureIndex)
    {
        const FString File = FString::Printf(TEXT("frame-%03d.png"), ++WalkthroughCaptureIndex);
        FScreenshotRequest::RequestScreenshot(FPaths::Combine(WalkthroughCaptureDir, File), true, false);
    }
    WalkthroughTime += DeltaSeconds;
    if (ScanTime >= SurveyCamera.Last().Seconds && !WalkthroughCaptureDir.IsEmpty())
    {
        UE_LOG(LogTemp, Display, TEXT("ROOM_WALKTHROUGH completed scan_seconds=%.2f distance_m=%.2f frames=%d"),
            ScanTime, WalkthroughTravel / 100, WalkthroughCaptureIndex);
        FPlatformMisc::RequestExitWithStatus(false, 0);
    }
}

FString ARoomDrone::WalkthroughStatus() const
{
    const auto& Frame = SurveyCamera[WalkthroughIndex];
    return FString::Printf(TEXT("Scan %5.1f s  |  %d positioned BLE readings  |  %d provisional origins"),
        Frame.Seconds, Frame.Readings, Frame.Origins);
}

void ARoomDrone::EnableVisionPilot(bool bTest)
{
    bVisionPilot = true;
    bVisionTest = bTest;
    VisionStart = GetActorLocation();
}

void ARoomDrone::EnableScentPilot(int32 Signal, bool bFrozen)
{
    ScentSignal = Signal;
    bFrozenScent = bFrozen;
}

bool ARoomDrone::EnableMovingBeacon(bool bTest)
{
    const FVector Origin = GetActorLocation();
    FCollisionQueryParams Query(SCENE_QUERY_STAT(RoomBeaconRoute), false, this);
    double Best = 0;
    for (int32 Yaw = 0; Yaw < 360; Yaw += 15)
    {
        const FVector Direction = FRotator(0, Yaw, 0).Vector();
        FHitResult Hit;
        const FVector End = Origin + Direction * 300;
        const bool bHit = GetWorld()->SweepSingleByChannel(Hit, Origin, End, FQuat::Identity,
            ECC_Pawn, FCollisionShape::MakeSphere(15), Query);
        const double Clearance = bHit ? Hit.Distance : 300;
        if (Clearance > Best)
        {
            Best = Clearance;
            BeaconStart = Origin + Direction * 90;
            BeaconEnd = Origin + Direction * (Clearance - 15);
        }
    }
    if (Best < 175) { return false; }
    const bool bFlyAxes = FParse::Param(FCommandLine::Get(), TEXT("RoomFlyAxes"));
    if (bFlyAxes)
    {
        const FVector Elevated = BeaconEnd + FVector(0, 0, 45);
        FHitResult Hit;
        if (!GetWorld()->SweepSingleByChannel(Hit, BeaconStart, Elevated, FQuat::Identity,
            ECC_Pawn, FCollisionShape::MakeSphere(15), Query))
        {
            BeaconEnd = Elevated;
        }
    }
    BeaconPosition = BeaconStart;
    BeaconObserverStart = Origin;
    if (!bFlyAxes)
    {
        const FVector Direction = (BeaconEnd - BeaconStart).GetSafeNormal();
        const FVector Side(-Direction.Y, Direction.X, 0);
        for (double Sign : {-1.0, 1.0})
        {
            const FVector End = BeaconStart + Side * Sign * 125;
            FHitResult Hit;
            if (!GetWorld()->SweepSingleByChannel(Hit, BeaconStart, End, FQuat::Identity,
                ECC_Pawn, FCollisionShape::MakeSphere(10), Query))
            {
                AversiveBeacons.Add(End);
            }
        }
        if (AversiveBeacons.IsEmpty()) { return false; }
    }
    if (bFlyAxes)
    {
        FString Json;
        TSharedPtr<FJsonObject> Weights;
        const FString Path = FPaths::Combine(FPaths::ProjectDir(), TEXT("Samples/FlyAxes.json"));
        if (!FFileHelper::LoadFileToString(Json, *Path) ||
            !FJsonSerializer::Deserialize(TJsonReaderFactory<>::Create(Json), Weights) || !Weights.IsValid() ||
            !Numbers(*Weights, TEXT("left_weights"), 4, FlyLeftWeights) ||
            !Numbers(*Weights, TEXT("right_weights"), 4, FlyRightWeights))
        {
            FlyLeftWeights.Reset();
            UE_LOG(LogTemp, Error, TEXT("ROOM_FLY_AXES invalid or missing Samples/FlyAxes.json"));
            return false;
        }
        bFlyZeroActivity = FParse::Param(FCommandLine::Get(), TEXT("RoomFlyZeroActivity"));
    }
    bMovingBeacon = true;
    bVisionTest = bTest;
    bBeaconOverview = FParse::Param(FCommandLine::Get(), TEXT("RoomMovingBLEOverview"));
    if (bBeaconOverview) { Camera->bUsePawnControlRotation = false; }
    return true;
}

void ARoomDrone::TickBeaconInputs(float DeltaSeconds, FVector Previous)
{
    const FVector Eye = GetActorLocation();
    const double Length = FVector::Dist(BeaconStart, BeaconEnd);
    const double Phase = FMath::Fmod(BeaconTime * 26.0 / Length, 2.0);
    BeaconPosition = FMath::Lerp(BeaconStart, BeaconEnd, 1.0 - FMath::Abs(1.0 - Phase));
    DrawDebugSphere(GetWorld(), BeaconPosition, 14, 16, FColor::Green, false, 0, 0, 3);
    if (FlyLeftWeights.IsEmpty())
    {
        for (const FVector& Beacon : AversiveBeacons)
        {
            DrawDebugSphere(GetWorld(), Beacon, 14, 16, FColor::Red, false, 0, 0, 3);
        }
    }
    if (bBeaconOverview)
    {
        const FVector Focus = .6 * Eye + .4 * BeaconPosition;
        const FVector Offset(-160, -200, 430);
        Camera->SetWorldLocationAndRotation(Focus + Offset, (-Offset).Rotation());
        const FVector Lift(0, 0, 12);
        DrawDebugSphere(GetWorld(), Eye + Lift, 12, 14, FColor::Cyan, false, 0, 0, 3);
        if (!Previous.Equals(Eye))
        {
            DrawDebugLine(GetWorld(), Previous + Lift, Eye + Lift, FColor::Cyan, false, 4, 0, 2);
        }
    }
    if (BeaconTime + 1e-5 >= NextBeaconSample)
    {
        NextBeaconSample = (FMath::FloorToInt((BeaconTime + 1e-5) * 5) + 1) * 0.2;
        const auto Rssi = [](const FVector& Receiver, const FVector& Beacon)
        {
            return -45.0 - 19.0 * FMath::LogX(10.0, FMath::Max(0.35, FVector::Dist(Receiver, Beacon) / 100.0));
        };
        TargetInput = Rssi(Eye, BeaconPosition);
        AversiveInputs.Reset();
        for (const FVector& Beacon : AversiveBeacons) { AversiveInputs.Add(Rssi(Eye, Beacon)); }
        if (!FlyLeftWeights.IsEmpty())
        {
            const double Yaw = GetController()->GetControlRotation().Yaw;
            const FVector Probe = FRotator(0, Yaw + 90, 0).Vector() * 35;
            const auto Strength = [](double Dbm) { return FMath::Clamp((Dbm + 75) / 40, 0.0, 1.0); };
            double Inputs[] = {Strength(Rssi(Eye - Probe, BeaconPosition)), Strength(Rssi(Eye + Probe, BeaconPosition)), 0, 0};
            if (const auto* Mode = GetWorld()->GetAuthGameMode<ARoomSurveyMode>())
            {
                const auto Stress = [&](FVector Receiver, int32& Count)
                {
                    const auto Heard = Mode->SampleRadio(Receiver);
                    Count = Heard.Num();
                    double Sum = 0;
                    // The moving target is synthetic and lives outside the captured BLE IDs.
                    for (const auto& Signal : Heard)
                    {
                        Sum += FMath::Clamp((Signal.Value + 100.0) / 60.0, 0.0, 1.0);
                    }
                    return 1.0 - FMath::Exp(-Sum / 128.0);
                };
                Inputs[2] = Stress(Eye - Probe, StressLeftCount);
                Inputs[3] = Stress(Eye + Probe, StressRightCount);
            }
            FVector2D Activity = FVector2D::ZeroVector;
            if (!bFlyZeroActivity)
            {
                for (int32 Channel = 0; Channel < 4; ++Channel)
                {
                    Activity += FVector2D(FlyLeftWeights[Channel], FlyRightWeights[Channel]) * Inputs[Channel];
                }
            }
            if (!FlyNeutral.IsSet()) { FlyNeutral = Activity; }
            const FVector2D Delta = Activity - FlyNeutral.GetValue();
            // Differential and common-mode activity drive point-mass velocity in the simulator.
            FlyAxes = FVector2D(FMath::Clamp((Delta.Y - Delta.X) * 600, -65.0, 65.0),
                FMath::Clamp((Delta.X + Delta.Y) * 220, -50.0, 50.0));
            if (bVisionTest)
            {
                UE_LOG(LogTemp, Display, TEXT("ROOM_FLY_AXES t=%.2f left=%.5f right=%.5f lateral=%.3f vertical=%.3f displacement=%.3f cm"),
                    BeaconTime, Activity.X, Activity.Y, FlyAxes.X, FlyAxes.Y, FVector::Dist(Eye, BeaconObserverStart));
                UE_LOG(LogTemp, Display, TEXT("ROOM_SCENT_FRAME %.2f %.4f %.4f %.4f %.4f %.4f %.4f %d %d %.5f %.5f %.2f %d"),
                    BeaconTime, Eye.X, Eye.Y, Eye.Z, BeaconPosition.X, BeaconPosition.Y, BeaconPosition.Z,
                    StressLeftCount, StressRightCount, Inputs[2], Inputs[3], TargetInput, bFlyCollisionBlocked ? 1 : 0);
            }
        }
        if (bVisionTest)
        {
            UE_LOG(LogTemp, Display, TEXT("ROOM_BLE_INPUT t=%.2f target=%.2f other1=%.2f other2=%.2f displacement=%.2f cm"),
                BeaconTime, TargetInput, AversiveInputs.Num() > 0 ? AversiveInputs[0] : -100.0,
                AversiveInputs.Num() > 1 ? AversiveInputs[1] : -100.0,
                FVector::Dist(Eye, BeaconObserverStart));
        }
    }
    const int32 PreviousFrame = FMath::FloorToInt(BeaconTime * 8);
    BeaconTime += DeltaSeconds;
    const int32 CaptureFrame = FMath::FloorToInt(BeaconTime * 8);
    FString CaptureDir;
    if (CaptureFrame != PreviousFrame && CaptureFrame <= 112 &&
        FParse::Value(FCommandLine::Get(), TEXT("RoomVisionCapture="), CaptureDir))
    {
        FScreenshotRequest::RequestScreenshot(
            FPaths::Combine(CaptureDir, FString::Printf(TEXT("frame-%03d.png"), CaptureFrame)), true, false);
    }
    if (bVisionTest && BeaconTime >= 14) { FPlatformMisc::RequestExitWithStatus(false, 0); }
}

double ARoomDrone::ScentTurn(double Heading, FVector Position)
{
    if (VisionTime + 1e-5 >= NextScentSample)
    {
        NextScentSample += 0.2;
        const auto* Mode = GetWorld()->GetAuthGameMode<ARoomSurveyMode>();
        const auto Observed = Mode ? Mode->SampleSignal(Position, ScentSignal) : TOptional<double>();
        ++ScentSamples;
        LastField = Observed;
        if (Observed.IsSet())
        {
            ++ScentSeen;
            if (!FirstField.IsSet()) { FirstField = Observed; }
            if (!PeakField.IsSet() || Observed.GetValue() > PeakField.GetValue()) { PeakField = Observed; }
        }
        if (!bSampledScent) { FrozenScent = Observed; }
        bSampledScent = true;
        CurrentScent = bFrozenScent ? FrozenScent : Observed;
        if (CurrentScent.IsSet())
        {
            ScentTrail.Emplace(FVector2D(Position.X, Position.Y) / 100.0, CurrentScent.GetValue());
            if (ScentTrail.Num() > 12) { ScentTrail.RemoveAt(0); }
        }
        else
        {
            ScentTrail.Reset();
        }
    }

    // Use a sweeping search until there is enough recent motion to fit a local slope.
    const double Cast = 25 * FMath::Sin(VisionTime * 1.8);
    if (ScentTrail.Num() < 5) { return Cast + 22; }
    FVector2D Center = FVector2D::ZeroVector;
    double Average = 0;
    for (const auto& Sample : ScentTrail) { Center += Sample.Key; Average += Sample.Value; }
    Center /= ScentTrail.Num();
    Average /= ScentTrail.Num();
    double XX = 0.12, YY = 0.12, XY = 0, XS = 0, YS = 0;
    for (const auto& Sample : ScentTrail)
    {
        const FVector2D P = Sample.Key - Center;
        const double S = Sample.Value - Average;
        XX += P.X * P.X;
        YY += P.Y * P.Y;
        XY += P.X * P.Y;
        XS += P.X * S;
        YS += P.Y * S;
    }
    const FVector2D Gradient(YY * XS - XY * YS, XX * YS - XY * XS);
    if (Gradient.Size() / (XX * YY - XY * XY) < 0.8) { return Cast + 22; }
    const double Target = FMath::RadiansToDegrees(FMath::Atan2(Gradient.Y, Gradient.X));
    return FMath::Clamp(FMath::FindDeltaAngleDegrees(Heading, Target) * 1.5 + Cast, -80.0, 80.0);
}

FString ARoomDrone::VisionStatus() const
{
    if (bMovingBeacon)
    {
        FString Channels = FString::Printf(TEXT("Target  %.1f dBm"), TargetInput);
        for (int32 Index = 0; !UsesFlyAxes() && Index < AversiveInputs.Num(); ++Index)
        {
            Channels += FString::Printf(TEXT("    |    Aversive %d  %.1f dBm"), Index + 1, AversiveInputs[Index]);
        }
        if (UsesFlyAxes())
        {
            Channels += FString::Printf(TEXT("    |    Stress BLE L %d / R %d    |    Lateral %+.1f  Vertical %+.1f cm/s"),
                StressLeftCount, StressRightCount, FlyAxes.X, FlyAxes.Y);
        }
        return Channels;
    }
    if (IsScentPilot())
    {
        const FString Reading = CurrentScent.IsSet()
            ? FString::Printf(TEXT("%.1f dBm"), CurrentScent.GetValue()) : TEXT("no coverage");
        return FString::Printf(TEXT("BLE %d · %s · %s"), ScentSignal, *Reading,
            bFrozenScent ? TEXT("frozen input") : TEXT("spatial input"));
    }
    return bVisionPilot
        ? FString::Printf(TEXT("Depth pilot | left %.1f m · ahead %.1f m · right %.1f m"),
            LeftClearance / 100, ForwardClearance / 100, RightClearance / 100)
        : FString();
}

void ARoomDrone::TickVision(float DeltaSeconds, APlayerController& PC)
{
    // Sample three sectors of a simulated forward depth sensor in camera coordinates.
    // The steering rule receives only range values. The world sweep enforces collision.
    constexpr double Range = 450;
    FRotator Heading(0, PC.GetControlRotation().Yaw, 0);
    FCollisionQueryParams Query(SCENE_QUERY_STAT(RoomVision), false, this);
    const FVector Eye = GetActorLocation();
    const auto Depth = [&](double Angle, double Pitch)
    {
        FHitResult Hit;
        const auto Direction = FRotator(Pitch, Heading.Yaw + Angle, 0).Vector();
        return GetWorld()->LineTraceSingleByChannel(Hit, Eye, Eye + Direction * Range, ECC_Pawn, Query)
            ? Hit.Distance : Range;
    };
    const auto Sector = [&](double Angle)
    {
        double Closest = Range;
        for (const double Offset : {-10.0, 0.0, 10.0})
        {
            for (const double Pitch : {-12.0, 0.0, 12.0})
            {
                Closest = FMath::Min(Closest, Depth(Angle + Offset, Pitch));
            }
        }
        return Closest;
    };
    LeftClearance = Sector(-35);
    ForwardClearance = Sector(0);
    RightClearance = Sector(35);
    if (FMath::Abs(RightClearance - LeftClearance) > 25)
    {
        TurnDirection = RightClearance > LeftClearance ? 1 : -1;
    }
    const double Avoidance = 1 - FMath::Clamp((ForwardClearance - 55) / 120, 0.0, 1.0);
    const double PreferredTurn = IsScentPilot()
        ? ScentTurn(Heading.Yaw, Eye)
        : 15 * FMath::Clamp((RightClearance - LeftClearance) / 150, -1.0, 1.0);
    const float YawStep = DeltaSeconds * (95 * TurnDirection * Avoidance + (1 - Avoidance) * PreferredTurn);
    Heading.Yaw += YawStep;
    PC.SetControlRotation(Heading);

    const double Speed = (IsScentPilot() ? 65 : 100) * FMath::Clamp((ForwardClearance - 60) / 100, 0.0, 1.0);
    FHitResult Hit;
    AddActorWorldOffset(Heading.Vector() * Speed * DeltaSeconds, true, &Hit);
    VisionBlocks += Hit.IsValidBlockingHit() ? 1 : 0;
    VisionTravel += FVector::Dist(GetActorLocation(), Eye);
    VisionTurn += FMath::Abs(YawStep);
    const int32 PreviousFrame = FMath::FloorToInt(VisionTime * 8);
    VisionTime += DeltaSeconds;
    const int32 CaptureFrame = FMath::FloorToInt(VisionTime * 8);
    FString CaptureDir;
    if (CaptureFrame != PreviousFrame && CaptureFrame <= 112 &&
        FParse::Value(FCommandLine::Get(), TEXT("RoomVisionCapture="), CaptureDir))
    {
        FScreenshotRequest::RequestScreenshot(
            FPaths::Combine(CaptureDir, FString::Printf(TEXT("frame-%03d.png"), CaptureFrame)),
            true, false);
    }
    if (bVisionTest && VisionTime >= 14)
    {
        const bool bPassed = VisionTravel > 300 && VisionTurn > 45 && VisionBlocks == 0;
        UE_LOG(LogTemp, Display, TEXT("ROOM_VISION %s travel=%.2fm displacement=%.2fm turn=%.1fdeg blocks=%d"),
            bPassed ? TEXT("PASS") : TEXT("FAIL"), VisionTravel / 100,
            FVector::Dist(VisionStart, GetActorLocation()) / 100, VisionTurn, VisionBlocks);
        if (IsScentPilot())
        {
            const auto Format = [](const TOptional<double>& Number)
            {
                return Number.IsSet() ? FString::Printf(TEXT("%.2f"), Number.GetValue()) : TEXT("missing");
            };
            UE_LOG(LogTemp, Display, TEXT("ROOM_SCENT signal=%d frozen=%d observed=%d/%d first=%s last=%s peak=%s"),
                ScentSignal, bFrozenScent, ScentSeen, ScentSamples, *Format(FirstField), *Format(LastField), *Format(PeakField));
        }
        FPlatformMisc::RequestExitWithStatus(false, IsScentPilot() ? 0 : (bPassed ? 0 : 1));
    }
}

ARoomSurveyMode::ARoomSurveyMode()
{
    PrimaryActorTick.bCanEverTick = true;
    DefaultPawnClass = ARoomDrone::StaticClass();
    HUDClass = ARoomSurveyHUD::StaticClass();
}

void ARoomSurveyMode::LoadPeople()
{
    FString Path, Text;
    TSharedPtr<FJsonObject> Data;
    if (!FParse::Value(FCommandLine::Get(), TEXT("RoomPeople="), Path)) { return; }
    if (!FFileHelper::LoadFileToString(Text, *Path) ||
        !FJsonSerializer::Deserialize(TJsonReaderFactory<>::Create(Text), Data) || !Data.IsValid())
    {
        UE_LOG(LogTemp, Warning, TEXT("Could not load the people replay."));
        return;
    }
    int32 PointCount = 0;
    for (const auto& Entry : Items(*Data, TEXT("frames")))
    {
        const TSharedPtr<FJsonObject>* Object = nullptr;
        FRoomPersonFrame Frame;
        if (!Entry->TryGetObject(Object) || !(*Object)->TryGetNumberField(TEXT("seconds"), Frame.Seconds) ||
            !FMath::IsFinite(Frame.Seconds) || (!People.IsEmpty() && Frame.Seconds <= People.Last().Seconds))
        {
            continue;
        }
        for (const auto& Point : Items(**Object, TEXT("points")))
        {
            const TArray<TSharedPtr<FJsonValue>>* Values;
            if (!Point->TryGetArray(Values) || Values->Num() != 6) { continue; }
            double V[6];
            bool bValid = true;
            for (int32 I = 0; I < 6; ++I)
            {
                if (!(*Values)[I]->TryGetNumber(V[I]) || !FMath::IsFinite(V[I]))
                {
                    bValid = false;
                    break;
                }
            }
            if (!bValid) { continue; }
            const auto Color = [&V](int32 I) { return static_cast<uint8>(FMath::Clamp(V[I], 0.0, 255.0)); };
            Frame.Points.Emplace(UnrealPosition(V[0], V[1], V[2]), FColor(Color(3), Color(4), Color(5)));
        }
        PointCount += Frame.Points.Num();
        People.Add(MoveTemp(Frame));
    }
    UE_LOG(LogTemp, Display, TEXT("Room people replay: %d frames, %d points"), People.Num(), PointCount);
}

void ARoomSurveyMode::Tick(float DeltaSeconds)
{
    Super::Tick(DeltaSeconds);
    if (bLayerMode) { TickLayers(); }
    if (People.IsEmpty()) { return; }
    const double Duration = People.Last().Seconds - People[0].Seconds + 0.5;
    PeopleTime = FMath::Fmod(PeopleTime + DeltaSeconds, Duration);
    const double Timestamp = People[0].Seconds + PeopleTime;
    const FRoomPersonFrame* Frame = &People[0];
    for (const auto& Candidate : People)
    {
        if (Candidate.Seconds > Timestamp) { break; }
        Frame = &Candidate;
    }
    if (Timestamp - Frame->Seconds > 0.75) { return; }
    for (const auto& Point : Frame->Points)
    {
        DrawDebugPoint(GetWorld(), Point.Key, 5.0, Point.Value, false, 0.0);
    }
}

void ARoomSurveyMode::StartPlay()
{
    Super::StartPlay();
    auto* World = GetWorld();
    auto* PC = World->GetFirstPlayerController();
    const bool bSmoke = FParse::Param(FCommandLine::Get(), TEXT("RoomScanSmoke"));
    const bool bBluetoothPins = FParse::Param(FCommandLine::Get(), TEXT("RoomBluetoothPins"));
    FString WalkthroughPath;
    const bool bWalkthrough = FParse::Value(FCommandLine::Get(), TEXT("RoomWalkthrough="), WalkthroughPath);
    const bool bMovingBeacon = FParse::Param(FCommandLine::Get(), TEXT("RoomMovingBLE"));
    FString GaussianPath;
    bLayerMode = FParse::Value(FCommandLine::Get(), TEXT("RoomLayers="), GaussianPath) && !bWalkthrough;
    int32 ScentTarget = 0;
    FParse::Value(FCommandLine::Get(), TEXT("RoomScentSignal="), ScentTarget);
    const bool bVision = ScentTarget > 0 || FParse::Param(FCommandLine::Get(), TEXT("RoomVision")) ||
                         FParse::Param(FCommandLine::Get(), TEXT("RoomVisionTest"));
    FString ScanPath;
    if (!FParse::Value(FCommandLine::Get(), TEXT("RoomScan="), ScanPath))
    {
        ScanPath = FPaths::Combine(FPaths::ProjectDir(), TEXT("Samples/Signals.json"));
    }
    FString Json;
    TSharedPtr<FJsonObject> Data;
    if (!FFileHelper::LoadFileToString(Json, *ScanPath) ||
        !FJsonSerializer::Deserialize(TJsonReaderFactory<>::Create(Json), Data) || !Data.IsValid())
    {
        Status = TEXT("Could not load the scan. Pass -RoomScan= with the Signals.json path.");
        UE_LOG(LogTemp, Error, TEXT("%s"), *Status);
        if (bSmoke) { FPlatformMisc::RequestExitWithStatus(false, 1); }
        return;
    }
    const TSharedPtr<FJsonObject>* Geometry = nullptr;
    if (!Data->TryGetObjectField(TEXT("geometry"), Geometry) ||
        Items(**Geometry, TEXT("walls")).IsEmpty())
    {
        Status = TEXT("This scan has no wall geometry. Export it again from Room Scent.");
        UE_LOG(LogTemp, Error, TEXT("%s"), *Status);
        if (bSmoke) { FPlatformMisc::RequestExitWithStatus(false, 1); }
        return;
    }

    UStaticMesh* Cube = LoadObject<UStaticMesh>(nullptr, TEXT("/Engine/BasicShapes/Cube.Cube"));
    check(Cube);
    FBox WallBounds(ForceInit);
    double FloorHeight = TNumericLimits<double>::Max();
    int32 BoxCount = 0;
    int32 FloorCount = 0;
    UPrimitiveComponent* VisualMesh = nullptr;
    const bool bUseRebuiltMesh = AddRebuiltMesh(*World, false, &VisualMesh);
    LayerMesh = VisualMesh;
    const bool bLidarCollision = AddRebuiltMesh(*World, true);
    for (const TCHAR* Category : {TEXT("walls"), TEXT("floors"), TEXT("objects")})
    {
        const bool bWall = FCString::Strcmp(Category, TEXT("walls")) == 0;
        const bool bFloor = FCString::Strcmp(Category, TEXT("floors")) == 0;
        for (const auto& Entry : Items(**Geometry, Category))
        {
            const TSharedPtr<FJsonObject>* Object = nullptr;
            TArray<double> M;
            TArray<double> D;
            if (!Entry->TryGetObject(Object) || !Numbers(**Object, TEXT("transform"), 16, M) ||
                !Numbers(**Object, TEXT("dimensions"), 3, D))
            {
                continue;
            }
            const FVector Position = UnrealPosition(M[12], M[13], M[14]);
            const FVector X = UnrealPosition(M[0], M[1], M[2]).GetSafeNormal();
            const FVector Y = UnrealPosition(M[8], M[9], M[10]).GetSafeNormal();
            const FRotator Orientation = FRotationMatrix::MakeFromXY(X, Y).Rotator();
            const FVector Dimensions(FMath::Max(4.0, D[0] * 100),
                                     FMath::Max(4.0, D[2] * 100),
                                     FMath::Max(4.0, D[1] * 100));
            AddBox(*World, *Cube, Position, Orientation, Dimensions, !bUseRebuiltMesh, !bLidarCollision);
            ++BoxCount;
            if (bWall)
            {
                WallBounds += Position + X * Dimensions.X / 2;
                WallBounds += Position - X * Dimensions.X / 2;
                FloorHeight = FMath::Min(FloorHeight, Position.Z - Dimensions.Z / 2);
            }
            FloorCount += bFloor ? 1 : 0;
        }
    }
    if (!WallBounds.IsValid)
    {
        Status = TEXT("Could not read any wall transforms.");
        UE_LOG(LogTemp, Error, TEXT("%s"), *Status);
        if (bSmoke) { FPlatformMisc::RequestExitWithStatus(false, 1); }
        return;
    }

    const FVector Center = WallBounds.GetCenter();
    if (FloorCount == 0)
    {
        const FVector Size = WallBounds.GetSize();
        AddBox(*World, *Cube, FVector(Center.X, Center.Y, FloorHeight - 2), FRotator::ZeroRotator,
               FVector(FMath::Max(Size.X, 100.0), FMath::Max(Size.Y, 100.0), 4), !bUseRebuiltMesh, !bLidarCollision);
    }
    // Room scans have no lighting. Use soft directional fill on all wall orientations.
    auto* Key = World->SpawnActor<ADirectionalLight>(FVector::ZeroVector, FRotator(-48, -35, 0));
    Key->GetLightComponent()->SetIntensity(2.6);
    CastChecked<UDirectionalLightComponent>(Key->GetLightComponent())->SetForwardShadingPriority(1);
    Key->GetLightComponent()->SetLightColor(FLinearColor(1.0f, 0.94f, 0.85f));
    for (const float Yaw : {0.0f, 90.0f, 180.0f, 270.0f})
    {
        auto* Fill = World->SpawnActor<ADirectionalLight>(FVector::ZeroVector, FRotator(-24, Yaw, 0));
        Fill->GetLightComponent()->SetIntensity(1.45);
        Fill->GetLightComponent()->SetLightColor(FLinearColor(0.86f, 0.93f, 1.0f));
        Fill->GetLightComponent()->SetCastShadows(false);
    }

    for (const auto& Entry : Items(*Data, TEXT("readings")))
    {
        const TSharedPtr<FJsonObject>* Object = nullptr;
        TArray<double> P;
        int32 Id;
        double Dbm;
        if (Entry->TryGetObject(Object) && Numbers(**Object, TEXT("position"), 3, P) &&
            (*Object)->TryGetNumberField(TEXT("signal"), Id) && (*Object)->TryGetNumberField(TEXT("dbm"), Dbm) &&
            FMath::IsFinite(Dbm))
        {
            Readings.Add({Id, UnrealPosition(P[0], P[1], P[2]), Dbm});
        }
    }

    int32 SourceCount = 0;
    for (const auto& Entry : Items(*Data, TEXT("sources")))
    {
        const TSharedPtr<FJsonObject>* Object = nullptr;
        TArray<double> P;
        int32 Id;
        double Radius;
        if (Entry->TryGetObject(Object) && Numbers(**Object, TEXT("position"), 2, P) &&
            (*Object)->TryGetNumberField(TEXT("id"), Id) && (*Object)->TryGetNumberField(TEXT("radius"), Radius) &&
            FMath::IsFinite(Radius) && Radius > 0 && Radius < 100)
        {
            const FVector Origin(P[0] * 100, P[1] * 100, FloorHeight + 5);
            if (bBluetoothPins)
            {
                // The fit resolves horizontal position. This display height makes the point visible.
                const FVector Pin = Origin + FVector(0, 0, 80);
                constexpr FColor BluetoothColor(43, 205, 255);
                DrawDebugSphere(World, Pin, 9, 12, BluetoothColor, true, -1, 0, 2.5);
                DrawDebugPoint(World, Pin, 9, BluetoothColor, true, -1);
            }
            else if (bLayerMode)
            {
                LayerOrigins.Add(Id, {Origin, true});
            }
            else if (!bVision && !bMovingBeacon && !bWalkthrough)
            {
                AddSource(*World, Origin, Id, Radius);
            }
            ++SourceCount;
        }
    }

    const FVector Start = Readings.IsEmpty() ? FVector(Center.X, Center.Y, FloorHeight + 145) : Readings[0].Position;
    if (PC)
    {
        APawn* Pawn = PC->GetPawn();
        if (!Pawn)
        {
            Pawn = World->SpawnActor<ARoomDrone>(Start, FRotator::ZeroRotator);
            if (Pawn) { PC->Possess(Pawn); }
        }
        else
        {
            Pawn->SetActorLocation(Start);
        }
        const bool bVisionTest = FParse::Param(FCommandLine::Get(), TEXT("RoomVisionTest"));
        if (auto* Drone = Cast<ARoomDrone>(PC->GetPawn()))
        {
            if (bWalkthrough)
            {
                if (!Drone->LoadWalkthrough(WalkthroughPath, FloorHeight))
                {
                    UE_LOG(LogTemp, Error, TEXT("ROOM_WALKTHROUGH could not load recorded camera poses"));
                    FPlatformMisc::RequestExitWithStatus(false, 1);
                    return;
                }
            }
            else if (bMovingBeacon)
            {
                if (!Drone->EnableMovingBeacon(bVisionTest))
                {
                    Status = TEXT("No clear room for test beacons from the scan start.");
                    UE_LOG(LogTemp, Error, TEXT("%s"), *Status);
                    if (bVisionTest) { FPlatformMisc::RequestExitWithStatus(false, 1); }
                }
            }
            else if (bVision)
            {
                Drone->EnableVisionPilot(bVisionTest);
                if (ScentTarget > 0)
                {
                    Drone->EnableScentPilot(ScentTarget, FParse::Param(FCommandLine::Get(), TEXT("RoomScentFrozen")));
                }
            }
        }
        PC->SetInputMode(FInputModeGameOnly());
        PC->bShowMouseCursor = false;
    }
    LoadPeople();
    if (bLayerMode) { InitializeLayers(GaussianPath, FloorHeight); }
    Status = FString::Printf(TEXT("%d obstacles · %d fitted origins · %d radio readings"),
                            BoxCount, SourceCount, Readings.Num());
    UE_LOG(LogTemp, Display, TEXT("Room Scent: %s"), *Status);

    if (bSmoke)
    {
        FHitResult Hit;
        FCollisionQueryParams Query;
        if (PC && PC->GetPawn()) { Query.AddIgnoredActor(PC->GetPawn()); }
        const bool bWallHit = World->SweepSingleByChannel(Hit, Start, Start + FVector(1000, 0, 0),
            FQuat::Identity, ECC_Pawn, FCollisionShape::MakeSphere(15), Query);
        const bool bRadio = !SampleRadio(Start).IsEmpty();
        bool bDroneBlocked = false;
        if (auto* Drone = PC ? Cast<ARoomDrone>(PC->GetPawn()) : nullptr)
        {
            FHitResult DroneHit;
            Drone->AddActorWorldOffset(FVector(1000, 0, 0), true, &DroneHit);
            bDroneBlocked = DroneHit.IsValidBlockingHit() && Drone->GetActorLocation().X < Start.X + 350;
        }
        const bool bPassed = bWallHit && bRadio && bDroneBlocked && SourceCount > 0 && BoxCount >= 4;
        UE_LOG(LogTemp, Display, TEXT("ROOM_SCAN_SMOKE %s (wall=%d radio=%d drone=%d)"),
               bPassed ? TEXT("PASS") : TEXT("FAIL"), bWallHit, bRadio, bDroneBlocked);
        FPlatformMisc::RequestExitWithStatus(false, bPassed ? 0 : 1);
    }
}

TOptional<double> ARoomSurveyMode::SampleSignal(FVector Position, int32 Signal) const
{
    double Sum = 0, Weight = 0;
    for (const FRadioPoint& Point : Readings)
    {
        if (Point.Signal != Signal) { continue; }
        const double Distance = FVector::DistSquared(Position, Point.Position);
        if (Distance > FMath::Square(125.0)) { continue; }
        const double W = 1.0 / (Distance + FMath::Square(25.0));
        Sum += W * Point.Dbm;
        Weight += W;
    }
    return Weight > 0 ? TOptional<double>(Sum / Weight) : TOptional<double>();
}

TArray<TPair<int32, double>> ARoomSurveyMode::SampleRadio(FVector Position) const
{
    struct FAccumulator { double WeightedDbm = 0; double Weight = 0; };
    TMap<int32, FAccumulator> Signals;
    for (const FRadioPoint& Point : Readings)
    {
        const double DistanceSquared = FVector::DistSquared(Position, Point.Position);
        if (DistanceSquared > FMath::Square(125.0)) { continue; }
        const double Weight = 1.0 / (DistanceSquared + FMath::Square(25.0));
        auto& Acc = Signals.FindOrAdd(Point.Signal);
        Acc.WeightedDbm += Weight * Point.Dbm;
        Acc.Weight += Weight;
    }

    TArray<TPair<int32, double>> Matches;
    for (const auto& Signal : Signals)
    {
        Matches.Emplace(Signal.Key, Signal.Value.WeightedDbm / Signal.Value.Weight);
    }
    Matches.Sort([](const auto& A, const auto& B) { return A.Value > B.Value; });
    return Matches;
}

void ARoomSurveyHUD::DrawHUD()
{
    Super::DrawHUD();
    const auto* Mode = GetWorld()->GetAuthGameMode<ARoomSurveyMode>();
    if (!Mode) { return; }
    if (Mode->HasLayers())
    {
        DrawRoomLayers(*Mode);
        return;
    }
    const auto* Drone = Cast<ARoomDrone>(GetOwningPawn());
    if (Drone && Drone->HasWalkthrough())
    {
        DrawRect(FLinearColor(0.015, 0.030, 0.048, 0.88), 14, 14, 540, 60);
        DrawText(TEXT("Room Scent  |  iPhone walkthrough  ·  5×"), FLinearColor::White, 24, 20);
        DrawText(Drone->WalkthroughStatus(), FLinearColor(0.62, 0.88, 0.85), 24, 42);
        return;
    }
    const FString Vision = Drone ? Drone->VisionStatus() : FString();
    if (FParse::Param(FCommandLine::Get(), TEXT("RoomBluetoothPins")))
    {
        DrawText(TEXT("Room Scent  |  Estimated Bluetooth positions"), FLinearColor::White, 20, 20);
        return;
    }
    const bool bScent = Drone && Drone->IsScentPilot();
    const bool bMoving = Drone && Drone->HasMovingBeacon();
    DrawText(bMoving ? TEXT("Room Scent  |  BLE input channels") : bScent ? TEXT("Room Scent  |  Following Bluetooth intensity")
             : Vision.IsEmpty() ? TEXT("Room Scent  |  WASD move · Q / E descend / climb · mouse look")
             : TEXT("Room Scent  |  Autonomous depth pilot"), FLinearColor::White, 20, 20);
    DrawText(bMoving ? (Drone->UsesFlyAxes() ? TEXT("DNg02 axes  |  WASD / Q / E override")
                                            : TEXT("Manual flight  |  WASD move · Q / E descend / climb"))
                    : bScent ? TEXT("Replayed radio field · depth avoids obstacles")
                    : Vision.IsEmpty() ? Mode->Status : TEXT("Forward depth only · fixed altitude"),
             FLinearColor::White, 20, 42);
    const APawn* Pawn = GetOwningPawn();
    if (!Pawn) { return; }
    if (!Vision.IsEmpty())
    {
        DrawText(Vision, FLinearColor::White, 20, 66);
        return;
    }
    const auto Signals = Mode->SampleRadio(Pawn->GetActorLocation());
    DrawText(Signals.IsEmpty() ? TEXT("Radio model: no readings within 1.25 m") : TEXT("Radio model: nearby readings"),
             FLinearColor::Yellow, 20, 70);
    for (int32 I = 0; I < FMath::Min(Signals.Num(), 3); ++I)
    {
        DrawText(FString::Printf(TEXT("BLE %d   %.0f dBm"), Signals[I].Key, Signals[I].Value),
                 FLinearColor::White, 20, 91 + 19 * I);
    }
}
