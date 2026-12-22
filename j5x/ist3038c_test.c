#include <stdio.h>
#include <stdint.h>
#include <stdbool.h>
#include <stddef.h>
#include <assert.h>
typedef uintptr_t vm_offset_t;
#define __improbable(x) x
static bool PE_parse_boot_argn(const char*a,void*b,int c){*(int*)b=1;return true;}
static void wt86047_udelay(uint32_t u){}
/* wired-AND bus + IST3038C slave */
static int msda=1,mscl=1,ssda=1; static int st=0,bits=0,dir=0,nb=0; static uint8_t sh; static uint32_t reg,data; static int dead=0; 
static uint32_t msg,coord[10]; static int stops=0,bad=0;
static int sda(void){return msda&&ssda;}
static uint32_t lookup(uint32_t r){ if(r==0xC0001000u)return 0x38c; if(r==0xB00B0104u)return msg; if(r>=0xB00B0108u&&r<0xB00B0108u+40&&!(r&3))return coord[(r-0xB00B0108u)/4]; bad++; return 0xdeadbeef;}
/* st:0 idle 1 rx 2 rx-ack 3 tx 4 tx-ack */
static void rise(void){ if(st==1){sh=sh<<1|sda();bits++;} else if(st==4){ if(sda()) st=5; } }
static void fall(void){
 if(st==1&&bits==8){ int ok=1; if(nb==0){dir=sh&1; ok=(sh>>1)==0x50&&!dead;} else reg=reg<<8|sh; nb++; if(ok){ssda=0;st=2;}else st=0; }
 else if(st==2){ ssda=1; bits=0; if(dir){data=lookup(reg);st=3;bits=0;ssda=data>>31&1;} else st=1; }
 else if(st==3){ bits++; if(bits%8==0){ssda=1;st=4;} else ssda=data>>(31-bits)&1; }
 else if(st==4){ st=3; ssda=data>>(31-bits)&1; } }
static void set(int c,int d){ int os=sda(),oc=mscl; if(c!=oc){ msda=d; mscl=c; if(c)rise(); else fall(); }
 else { msda=d; int ns=sda(); if(mscl&&os&&!ns){st=1;bits=0;nb=0;ssda=1;} else if(mscl&&!os&&ns){st=0;ssda=1;stops++;} } }
static void drv(uint32_t p,int v){ if(p==18)set(mscl,v); else if(p==19)set(v,msda);}
static inline void tlmm_gpio_in_cfg(vm_offset_t t,uint32_t p,uint32_t c){drv(p,1);}
static inline void tlmm_gpio_in(vm_offset_t t,uint32_t p){drv(p,1);}
static inline void tlmm_gpio_out_low(vm_offset_t t,uint32_t p){drv(p,0);}
static inline int tlmm_gpio_get(vm_offset_t t,uint32_t p){return p==18?sda():p==19?mscl:1;}
#include "gen.h"
int main(void){ uint32_t v=0; struct wt86047_touch_point pt[10];
 assert(j5x_ist_read(0,J5X_IST_REG_CHIPID,&v)); printf("chip %x\n",v); assert(v==0x38c);
 for(int k=0;k<20000;k++){ uint32_t r=k*2654435761u; int n=r%11; uint32_t pr=(r>>8)&0x3ff; msg=n<<12|pr; for(int i=0;i<10;i++)coord[i]=((r>>i)%720)<<12|((r>>(i+3))%1280)|(5u<<24);
  int g=j5x_ist_read_points(0,pt); assert(g==n); for(int i=0;i<n;i++){assert(pt[i].x==(int)((r>>i)%720)&&pt[i].y==(int)((r>>(i+3))%1280)&&pt[i].down==((pr>>i)&1));} }
 msg=15u<<12; assert(j5x_ist_read_points(0,pt)==-2);
 dead=1; assert(j5x_ist_read_points(0,pt)==-1); printf("dead: %s at %s\n",wt86047_i2c_diag.error,wt86047_i2c_diag.stage); assert(mscl&&sda()); dead=0;
 assert(j5x_ist_read(0,J5X_IST_REG_CHIPID,&v)&&v==0x38c); assert(!bad); puts("PASS"); }
