#include <cstdio>
#include <cassert>
#define HIGH 1
#define LOW 0
#define INPUT 0
#define OUTPUT 1
int pins[40], cmd=-1, adc=0, pulse;
unsigned long t=0;
void digitalWrite(int i,int v){pins[i]=v;}
int digitalRead(int i){return pins[i];}
int analogRead(int){return adc;}
void analogReadResolution(int){}
void pinMode(int,int){}
unsigned long millis(){return t;}
void delay(int n){t+=n;}
struct Port {void begin(int){} int read(){int x=cmd;cmd=-1;return x;} int available(){return cmd!=-1;} template<typename... T> void printf(const char* f,T... args){std::printf(f,args...);}} Serial;
