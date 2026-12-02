#include "kernel/types.h"
#include "user/user.h"

int main(void){
    printf("Hello hi this is harshal from xv6"); 
    printf("My Pid for this process is : %d \n",getpid()); 
    exit(0); 
}