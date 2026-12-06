#include <BLEDevice.h>

constexpr char kServiceUUID[] = "7B6864FA-8ED7-4D7B-A2F3-A729EAC0293A";
constexpr uint16_t kAdvertisementInterval = 160;  // 100 ms in 0.625 ms units.

void setup() {
  BLEDevice::init("Room Scent Seeed");

  BLEAdvertisementData packet;
  packet.setFlags(0x06);
  packet.setCompleteServices(BLEUUID(kServiceUUID));

  BLEAdvertising *advertising = BLEDevice::getAdvertising();
#if defined(CONFIG_NIMBLE_ENABLED)
  advertising->setAdvertisementType(BLE_GAP_CONN_MODE_NON);
#else
  advertising->setAdvertisementType(ADV_TYPE_NONCONN_IND);
#endif
  advertising->setScanResponse(false);
  advertising->setAdvertisementData(packet);
  advertising->setMinInterval(kAdvertisementInterval);
  advertising->setMaxInterval(kAdvertisementInterval);
  advertising->start();
}

void loop() {
  delay(1000);
}
