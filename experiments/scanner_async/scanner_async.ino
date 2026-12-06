#include <WiFi.h>
#include <BLEDevice.h>
#include <BLEScan.h>
#include <freertos/semphr.h>
struct Observation { char address[18]; int rssi; };
Observation observations[160]; int count = 0;
SemaphoreHandle_t observationLock;
class Callbacks : public BLEAdvertisedDeviceCallbacks {
  void onResult(BLEAdvertisedDevice device) override {
    String address=device.getAddress().toString();
    if(xSemaphoreTake(observationLock,0)!=pdTRUE)return;
    int i=0;while(i<count&&strcmp(observations[i].address,address.c_str())!=0)i++;
    if(i<160){if(i==count)count++;strncpy(observations[i].address,address.c_str(),17);observations[i].address[17]=0;observations[i].rssi=device.getRSSI();}
    xSemaphoreGive(observationLock);
  }
};
void setup(){
  Serial.begin(115200);delay(2000);observationLock=xSemaphoreCreateMutex();
  WiFi.mode(WIFI_STA);WiFi.disconnect();
  BLEDevice::init("");BLEScan *ble=BLEDevice::getScan();
  ble->setAdvertisedDeviceCallbacks(new Callbacks(),true);
  ble->setActiveScan(false);ble->setInterval(100);ble->setWindow(80);
  ble->start(0,[](BLEScanResults){});
  Serial.println("READY 200ms BLE windows; WiFi asynchronous");
}
void loop(){
  static int channel=1;static bool scanning=false;
  unsigned long start=millis();Serial.printf("BEGIN %lu\n",start);
  while((millis()-start)<200){
    if(scanning){
      int n=WiFi.scanComplete();
      if(n>=0){
        for(int i=0;i<n;i++)Serial.printf("WIFI %s %d %d\n",WiFi.BSSIDstr(i).c_str(),WiFi.RSSI(i),WiFi.channel(i));
        WiFi.scanDelete();channel=channel%11+1;scanning=false;
      }else if(n==-2){scanning=false;}
    }
    if(!scanning){int status=WiFi.scanNetworks(true,true,true,60,channel);scanning=(status==-1||status>=0);}
    unsigned long elapsed=millis()-start;
    if(elapsed<200)delay(min((unsigned long)5,200-elapsed));
  }
  Observation copy[160];int num=0;
  if(xSemaphoreTake(observationLock,pdMS_TO_TICKS(20))==pdTRUE){num=count;memcpy(copy,observations,num*sizeof(Observation));count=0;xSemaphoreGive(observationLock);}
  for(int i=0;i<num;i++)Serial.printf("BLE %s %d\n",copy[i].address,copy[i].rssi);
  Serial.printf("END %lu\n",millis());
}
