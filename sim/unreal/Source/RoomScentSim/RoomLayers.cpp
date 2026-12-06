#include "RoomSurvey.h"

#include "CanvasItem.h"
#include "Components/PrimitiveComponent.h"
#include "DrawDebugHelpers.h"
#include "Engine/Canvas.h"
#include "Engine/GameViewportClient.h"
#include "Engine/Texture2D.h"
#include "Framework/Application/SlateApplication.h"
#include "GameFramework/PlayerController.h"
#include "HAL/PlatformMisc.h"
#include "Misc/CommandLine.h"
#include "Misc/FileHelper.h"
#include "Misc/Parse.h"
#include "UnrealClient.h"
#include "Widgets/Input/SButton.h"
#include "Widgets/Input/SEditableTextBox.h"
#include "Widgets/Layout/SBorder.h"
#include "Widgets/Layout/SBox.h"
#include "Widgets/SBoxPanel.h"
#include "Widgets/Text/STextBlock.h"

namespace
{
    constexpr float PillarRadius = 45;
    const FLinearColor Mint(0.31f, 0.90f, 0.72f);

    const TCHAR* LayerName(ERoomLayer Layer)
    {
        switch (Layer)
        {
            case ERoomLayer::Carbon: return TEXT("Carbon pillars");
            case ERoomLayer::Lidar: return TEXT("LiDAR");
            default: return TEXT("Gaussian splats");
        }
    }

    class SRoomLayerMenu : public SCompoundWidget
    {
    public:
        SLATE_BEGIN_ARGS(SRoomLayerMenu) {}
            SLATE_ARGUMENT(TWeakObjectPtr<ARoomSurveyMode>, Mode)
        SLATE_END_ARGS()

        void Construct(const FArguments& Args)
        {
            Mode = Args._Mode;
            ChildSlot
            .HAlign(HAlign_Left).VAlign(VAlign_Center).Padding(34)
            [
                SNew(SBox).WidthOverride(460)
                [
                    SNew(SBorder).Padding(22).BorderImage(FCoreStyle::Get().GetBrush("WhiteBrush"))
                    .BorderBackgroundColor(FLinearColor(.026f, .079f, .105f, .98f))
                    [
                        SNew(SVerticalBox)
                        + SVerticalBox::Slot().AutoHeight().Padding(0, 0, 0, 12)
                        [ SNew(STextBlock).Text(FText::FromString(TEXT("Room layers")))
                            .Font(FCoreStyle::GetDefaultFontStyle("Bold", 22)).ColorAndOpacity(Mint) ]
                        + SVerticalBox::Slot().AutoHeight().Padding(0, 3)[ LayerButton(ERoomLayer::Carbon, TEXT("1   Carbon pillars")) ]
                        + SVerticalBox::Slot().AutoHeight().Padding(0, 3)[ LayerButton(ERoomLayer::Lidar, TEXT("2   LiDAR")) ]
                        + SVerticalBox::Slot().AutoHeight().Padding(0, 3)[ LayerButton(ERoomLayer::Gaussian, TEXT("3   Gaussian splats")) ]
                        + SVerticalBox::Slot().AutoHeight().Padding(0, 16, 0, 4)
                        [ SNew(STextBlock).Text(FText::FromString(TEXT("Friendly BLE target"))).ColorAndOpacity(Mint) ]
                        + SVerticalBox::Slot().AutoHeight()
                        [
                            SNew(SHorizontalBox)
                            + SHorizontalBox::Slot().AutoWidth()
                            [ SNew(SButton).Text(FText::FromString(TEXT("Previous"))).OnClicked_Lambda([this] { return Step(-1); }) ]
                            + SHorizontalBox::Slot().FillWidth(1).Padding(5, 0)
                            [ SAssignNew(TargetField, SEditableTextBox).Text(FText::AsNumber(Mode->GetTarget()))
                                .OnTextCommitted_Lambda([this](const FText&, ETextCommit::Type Commit) {
                                    if (Commit == ETextCommit::OnEnter) { Apply(); }
                                }) ]
                            + SHorizontalBox::Slot().AutoWidth().Padding(0, 0, 5, 0)
                            [ SNew(SButton).Text(FText::FromString(TEXT("Apply"))).OnClicked_Lambda([this] { return Apply(); }) ]
                            + SHorizontalBox::Slot().AutoWidth()
                            [ SNew(SButton).Text(FText::FromString(TEXT("Next"))).OnClicked_Lambda([this] { return Step(1); }) ]
                        ]
                        + SVerticalBox::Slot().AutoHeight().Padding(0, 7, 0, 12)
                        [ SNew(STextBlock).Text_Lambda([this] {
                            if (bInvalid) { return FText::FromString(TEXT("Enter a BLE ID present in this scan.")); }
                            const auto* Origin = Mode.IsValid() ? Mode->GetTargetOrigin() : nullptr;
                            return FText::FromString(Origin && Origin->bFitted ? TEXT("Position fitted from the scan")
                                                                              : TEXT("Position uses the strongest receiver sample"));
                        }).ColorAndOpacity(FLinearColor(.85f, .72f, .52f)) ]
                        + SVerticalBox::Slot().AutoHeight()
                        [ SNew(SButton).Text(FText::FromString(TEXT("Resume walking  ·  Esc"))).OnClicked_Lambda([this] {
                            if (Mode.IsValid()) { Mode->ToggleLayerMenu(); }
                            return FReply::Handled();
                        }) ]
                    ]
                ]
            ];
        }

        bool SupportsKeyboardFocus() const override { return true; }
        FReply OnPreviewKeyDown(const FGeometry&, const FKeyEvent& Event) override
        {
            if (!Mode.IsValid()) { return FReply::Unhandled(); }
            const FKey Key = Event.GetKey();
            if (Key == EKeys::Escape) { Mode->ToggleLayerMenu(); return FReply::Handled(); }
            return FReply::Unhandled();
        }

    private:
        TSharedRef<SWidget> LayerButton(ERoomLayer Layer, const TCHAR* Label)
        {
            const FText Text = FText::FromString(Label);
            return SNew(SButton).ContentPadding(FMargin(12, 8))
                .IsEnabled_Lambda([this, Layer] { return Mode.IsValid() && (Layer != ERoomLayer::Gaussian || Mode->HasGaussians()); })
                .Text_Lambda([this, Layer, Text] {
                    return Mode.IsValid() && Mode->GetLayer() == Layer
                        ? FText::FromString(Text.ToString() + TEXT("   •   Active")) : Text;
                }).OnClicked_Lambda([this, Layer] {
                    if (Mode.IsValid()) { Mode->SetLayer(Layer); }
                    return FReply::Handled();
                });
        }

        FReply Apply()
        {
            if (Mode.IsValid())
            {
                int32 Id = 0;
                bInvalid = !LexTryParseString(Id, *TargetField->GetText().ToString()) || !Mode->SetLayerTarget(Id);
            }
            return FReply::Handled();
        }

        FReply Step(int32 Direction)
        {
            if (Mode.IsValid())
            {
                Mode->StepLayerTarget(Direction);
                TargetField->SetText(FText::AsNumber(Mode->GetTarget()));
                bInvalid = false;
            }
            return FReply::Handled();
        }

        TWeakObjectPtr<ARoomSurveyMode> Mode;
        TSharedPtr<SEditableTextBox> TargetField;
        bool bInvalid = false;
    };
}

void ARoomSurveyMode::InitializeLayers(const FString& GaussianPath, double FloorHeight)
{
    TMap<int32, FRadioPoint> Strongest;
    for (const FRadioPoint& Reading : Readings)
    {
        const auto* Previous = Strongest.Find(Reading.Signal);
        if (!Previous || Reading.Dbm > Previous->Dbm) { Strongest.Add(Reading.Signal, Reading); }
    }
    for (const auto& Pair : Strongest)
    {
        if (!LayerOrigins.Contains(Pair.Key))
        {
            FRoomSignalOrigin Origin{Pair.Value.Position, false};
            Origin.Position.Z = FloorHeight + 5;
            LayerOrigins.Add(Pair.Key, Origin);
        }
    }
    LayerOrigins.GenerateKeyArray(LayerIds);
    LayerIds.Sort();
    if (!SetLayerTarget(25) && !LayerIds.IsEmpty()) { SetLayerTarget(LayerIds[0]); }
    if (const auto* Origin = GetTargetOrigin())
    {
        if (auto* PC = GetWorld()->GetFirstPlayerController(); PC && PC->GetPawn())
        {
            FCollisionQueryParams Query(SCENE_QUERY_STAT(RoomLayerStart), false, PC->GetPawn());
            for (const FRadioPoint& Reading : Readings)
            {
                const double Distance = FVector::Dist2D(Reading.Position, Origin->Position);
                if (Distance < 170 || Distance > 250 || GetWorld()->OverlapBlockingTestByChannel(
                    Reading.Position, FQuat::Identity, ECC_Pawn, FCollisionShape::MakeSphere(15), Query)) { continue; }
                PC->GetPawn()->SetActorLocation(Reading.Position);
                FRotator Look = (Origin->Position + FVector(0, 0, 72) - Reading.Position).Rotation();
                Look.Pitch = FMath::Clamp(Look.Pitch, -18.0, 18.0);
                PC->SetControlRotation(Look);
                break;
            }
        }
    }

    TArray<uint8> Bytes;
    if (IFileManager::Get().FileSize(*GaussianPath) <= 32 * 1024 * 1024 &&
        FFileHelper::LoadFileToArray(Bytes, *GaussianPath) && Bytes.Num() >= 8 &&
        FMemory::Memcmp(Bytes.GetData(), "RGS1", 4) == 0)
    {
        uint32 Count;
        FMemory::Memcpy(&Count, Bytes.GetData() + 4, 4);
        if (Bytes.Num() == 8 + 15ll * Count)
        {
            Gaussians.Reserve(Count);
            for (uint32 I = 0; I < Count; ++I)
            {
                const auto* Sample = Bytes.GetData() + 8 + 15ll * I;
                float P[3];
                FMemory::Memcpy(P, Sample, sizeof(P));
                if (!FMath::IsFinite(P[0]) || !FMath::IsFinite(P[1]) || !FMath::IsFinite(P[2])) { continue; }
                Gaussians.Add({FVector(P[0], P[2], P[1]) * 100.0, FColor(Sample[12], Sample[13], Sample[14])});
            }
        }
    }
    UE_LOG(LogTemp, Display, TEXT("ROOM_LAYERS ids=%d pillars=%d gaussians=%d"),
        LayerIds.Num(), GetPillarCount(), Gaussians.Num());
    FParse::Value(FCommandLine::Get(), TEXT("RoomLayerProof="), LayerProofDir);
}

double ARoomSurveyMode::GetPheromoneAge() const
{
    return FMath::Fmod(GetWorld()->GetTimeSeconds() - PheromoneStarted, 4.0) / 4.0;
}

bool ARoomSurveyMode::SetLayerTarget(int32 NewTarget)
{
    if (!LayerOrigins.Contains(NewTarget)) { return false; }
    LayerTarget = NewTarget;
    PheromoneStarted = GetWorld()->GetTimeSeconds();
    UE_LOG(LogTemp, Display, TEXT("ROOM_LAYERS target=%d fitted=%d"), LayerTarget, GetTargetOrigin()->bFitted);
    return true;
}

void ARoomSurveyMode::StepLayerTarget(int32 Direction)
{
    if (LayerIds.IsEmpty()) { return; }
    const int32 Previous = LayerIds.IndexOfByKey(LayerTarget);
    SetLayerTarget(LayerIds[(Previous + Direction + LayerIds.Num()) % LayerIds.Num()]);
}

void ARoomSurveyMode::SetLayer(ERoomLayer NewLayer)
{
    if (NewLayer == ERoomLayer::Gaussian && !HasGaussians()) { return; }
    Layer = NewLayer;
    if (LayerMesh) { LayerMesh->SetVisibility(Layer != ERoomLayer::Gaussian); }
    UE_LOG(LogTemp, Display, TEXT("ROOM_LAYERS switched=%s target=%d"), LayerName(Layer), LayerTarget);
}

void ARoomSurveyMode::ToggleLayerMenu()
{
    auto* PC = GetWorld()->GetFirstPlayerController();
    UGameViewportClient* Viewport = GetWorld()->GetGameViewport();
    if (!PC || !Viewport) { return; }
    if (LayerMenu.IsValid())
    {
        Viewport->RemoveViewportWidgetContent(LayerMenu.ToSharedRef());
        LayerMenu.Reset();
        PC->bShowMouseCursor = false;
        PC->SetInputMode(FInputModeGameOnly());
    }
    else
    {
        LayerMenu = SNew(SRoomLayerMenu).Mode(this);
        Viewport->AddViewportWidgetContent(LayerMenu.ToSharedRef(), 10);
        FInputModeGameAndUI Input;
        Input.SetWidgetToFocus(LayerMenu);
        Input.SetHideCursorDuringCapture(false);
        PC->bShowMouseCursor = true;
        PC->SetInputMode(Input);
    }
    UE_LOG(LogTemp, Display, TEXT("ROOM_LAYERS menu=%d"), IsLayerMenuOpen());
}

void ARoomSurveyMode::EndPlay(const EEndPlayReason::Type Reason)
{
    if (LayerMenu.IsValid())
    {
        if (auto* Viewport = GetWorld()->GetGameViewport())
        {
            Viewport->RemoveViewportWidgetContent(LayerMenu.ToSharedRef());
        }
        LayerMenu.Reset();
    }
    Super::EndPlay(Reason);
}

void ARoomSurveyMode::TickLayers()
{
    const auto* PC = GetWorld()->GetFirstPlayerController();
    if (!PC) { return; }
    if (!LayerProofDir.IsEmpty() && GetWorld()->GetTimeSeconds() > .75 * (LayerProofStep + 1))
    {
        const auto Capture = [&](const TCHAR* File) {
            FScreenshotRequest::RequestScreenshot(FPaths::Combine(LayerProofDir, File), true, false);
        };
        switch (LayerProofStep++)
        {
            case 0: ToggleLayerMenu(); break;
            case 1: Capture(TEXT("menu.png")); break;
            case 2: ToggleLayerMenu(); break;
            case 3: Capture(TEXT("carbon.png")); break;
            case 4: SetLayer(ERoomLayer::Lidar); StepLayerTarget(1); break;
            case 5: Capture(TEXT("lidar.png")); break;
            case 6: SetLayer(ERoomLayer::Gaussian); SetLayerTarget(25); break;
            case 7: Capture(TEXT("gaussian.png")); break;
            default: FPlatformMisc::RequestExitWithStatus(false, HasGaussians() ? 0 : 1); break;
        }
    }
    if (PC->WasInputKeyJustPressed(EKeys::Escape)) { ToggleLayerMenu(); }
    if (PC->WasInputKeyJustPressed(EKeys::One)) { SetLayer(ERoomLayer::Carbon); }
    if (PC->WasInputKeyJustPressed(EKeys::Two)) { SetLayer(ERoomLayer::Lidar); }
    if (PC->WasInputKeyJustPressed(EKeys::Three)) { SetLayer(ERoomLayer::Gaussian); }

    if (Layer == ERoomLayer::Carbon)
    {
        for (const auto& Pair : LayerOrigins)
        {
            if (Pair.Key == LayerTarget) { continue; }
            const FColor Color = Pair.Value.bFitted ? FColor(209, 101, 72) : FColor(117, 61, 53);
            const FVector Base = Pair.Value.Position;
            DrawDebugCylinder(GetWorld(), Base, Base + FVector(0, 0, 215), PillarRadius, 8, Color, false, 0, 0, 0);
        }
    }
    if (const auto* Target = GetTargetOrigin(); Target && Layer != ERoomLayer::Gaussian)
    {
        const double Age = GetPheromoneAge();
        const FVector Spot = Target->Position + FVector(0, 0, 72);
        DrawDebugSphere(GetWorld(), Spot, 11, 12, FColor(97, 255, 183), false, 0, 0, 2);
        DrawDebugSphere(GetWorld(), Spot, FMath::Lerp(220., 24., Age), 24,
            FColor(45, uint8(235 * (1 - Age)), uint8(176 * (1 - Age))), false, 0, 0, 1.4);
    }
}

void ARoomSurveyHUD::DrawGaussianLayer(const TArray<FRoomGaussian>& Gaussians)
{
    if (!GaussianTexture)
    {
        constexpr int Size = 32;
        TArray<FColor> Pixels;
        for (int Y = 0; Y < Size; ++Y)
        {
            for (int X = 0; X < Size; ++X)
            {
                const double R2 = (FMath::Square(X + .5 - Size / 2) + FMath::Square(Y + .5 - Size / 2)) / FMath::Square(Size / 6.0);
                Pixels.Emplace(255, 255, 255, R2 > 9 ? 0 : uint8(225 * FMath::Exp(-R2 / 2.0)));
            }
        }
        GaussianTexture = UTexture2D::CreateTransient(Size, Size, PF_B8G8R8A8, NAME_None,
            TConstArrayView64<uint8>(reinterpret_cast<const uint8*>(Pixels.GetData()), Pixels.Num() * sizeof(FColor)));
        GaussianTexture->NeverStream = true;
        GaussianTexture->UpdateResource();
    }
    if (!GaussianTexture->GetResource()) { return; }

    FVector Eye;
    FRotator Look;
    PlayerOwner->GetPlayerViewPoint(Eye, Look);
    const FVector Forward = Look.Vector();
    const double Scale = Canvas->SizeX * .5 / FMath::Tan(FMath::DegreesToRadians(
        PlayerOwner->PlayerCameraManager->GetFOVAngle() * .5));
    struct FProjected { float Depth; FVector2D Center; float Diameter; FColor Color; };
    TArray<FProjected> Visible;
    Visible.Reserve(Gaussians.Num() / 2);
    for (const auto& Splat : Gaussians)
    {
        const float Depth = FVector::DotProduct(Forward, Splat.Position - Eye);
        if (Depth < 20 || Depth > 3000) { continue; }
        const FVector Pixel = Canvas->Project(Splat.Position);
        const float Diameter = FMath::Clamp<float>(Scale * 23 / Depth, 2, 160);
        if (Pixel.X < -Diameter || Pixel.Y < -Diameter ||
            Pixel.X > Canvas->SizeX + Diameter || Pixel.Y > Canvas->SizeY + Diameter) { continue; }
        Visible.Add({Depth, FVector2D(Pixel.X, Pixel.Y), Diameter, Splat.Color});
    }
    Visible.Sort([](const FProjected& A, const FProjected& B) { return A.Depth > B.Depth; });
    for (const auto& Splat : Visible)
    {
        const FVector2D Extent(Splat.Diameter, Splat.Diameter);
        FCanvasTileItem Tile(Splat.Center - Extent / 2, GaussianTexture->GetResource(),
            Extent, FLinearColor(Splat.Color));
        Tile.BlendMode = SE_BLEND_Translucent;
        Canvas->DrawItem(Tile);
    }
}

void ARoomSurveyHUD::DrawRoomLayers(const ARoomSurveyMode& Mode)
{
    const auto* Target = Mode.GetTargetOrigin();
    if (Mode.GetLayer() == ERoomLayer::Gaussian && PlayerOwner)
    {
        DrawGaussianLayer(Mode.GetGaussians());
        if (Target)
        {
            const FVector Spot = Target->Position + FVector(0, 0, 72);
            FVector Eye;
            FRotator Look;
            PlayerOwner->GetPlayerViewPoint(Eye, Look);
            const double Depth = FVector::DotProduct(Spot - Eye, Look.Vector());
            if (Depth > 20)
            {
                const FVector At = Canvas->Project(Spot);
                const double Age = Mode.GetPheromoneAge();
                const float Radius = FMath::Clamp<float>((1.0 - Age) * 65 * 450 / Depth, 4, 220);
                for (int32 I = 0; I < 32; ++I)
                {
                    const double A = I * 2 * PI / 32, B = (I + 1) * 2 * PI / 32;
                    DrawLine(At.X + Radius * FMath::Cos(A), At.Y + Radius * FMath::Sin(A),
                             At.X + Radius * FMath::Cos(B), At.Y + Radius * FMath::Sin(B),
                             FLinearColor(.31, .90, .72, 1.0 - Age), 2);
                }
                DrawRect(Mint, At.X - 3, At.Y - 3, 6, 6);
            }
        }
    }
    DrawRect(FLinearColor(.017, .047, .064, .91), 14, 14, 520, 78);
    DrawText(FString::Printf(TEXT("%s  |  Friendly BLE %d"), LayerName(Mode.GetLayer()), Mode.GetTarget()), Mint, 24, 22);
    DrawText(FString::Printf(TEXT("%d other BLE  ·  0.45 m pillars  |  Target %s"),
        Mode.GetPillarCount(), Target && Target->bFitted ? TEXT("fitted") : TEXT("receiver proxy")),
        FLinearColor::White, 24, 43);
    DrawText(TEXT("Esc menu   ·   1/2/3 layers   ·   WASD move   ·   Q/E height"),
        FLinearColor(.73, .85, .9), 24, 64);
}
