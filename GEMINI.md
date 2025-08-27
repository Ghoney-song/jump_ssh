# 서버
두개 서버가 있습니다. 아래 두개 서버를 통해 동작을 수행하는 python 코드를 작성합니다.
host -> jump1(vsm) -> jump2(umc) -> server1(uic)
host -> jump1(vsm) -> jump2(umc) -> server2(upc)

# 환경
 - 접속 주소나 비밀번호 등은 .env파일을 통해 관리합니다.
 - pexpect를 통해 구현합니다.

# 동작
1. host에 있는 특정 파일들을 server1, server2에 옮깁니다.
2. 이때 jump2와 server1,2는 user로 접속한 뒤에 명령어를 실행하기 위해서는 "su -"를 통해 root권한을 얻어야만 해. pem키로는 허가되지 않아. 무조건 비밀번호를 이용해서 su -를 통해 root로 변경해야 해. 특히 jump2에서 server1,2로 파일을 옮길때 scp 등 명령어를 사용한다면 root로 획득해야 해. 
4. 그 뒤에 root 상태에서 server들에서 ssh 명령어들을 실행시킬거야.
