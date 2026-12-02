#include "kernel/types.h"
#include "kernel/stat.h"
#include "user/user.h"

int main(){
    printf("My curret pi is : %d \n",getpid()); 
    int pid = fork(); 
    if(pid==0){
        printf("im child with pid 0 and the uptime is %d \n",uptime()); 
    }else{
        wait(0); 
        printf("i am a parrent and just now its ended and with pid is : %d \n",getpid()); 
    }
    exit(0); 
}