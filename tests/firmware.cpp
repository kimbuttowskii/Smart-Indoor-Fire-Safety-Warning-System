#include "FireSafetyUSB/FireSafetyUSB.ino"
int main(){setup();t=500;loop();for(int c: "01230DRr"){if(!c)break;cmd=c;adc=c=='R'?999:1000;pins[27]=c=='R';loop();assert(pins[25]!=pins[26]);assert(pulse==((c=='2'||c=='3'||c=='r')?1700:1500));}}
