import pexpect
import sys
import os
from dotenv import load_dotenv

def transfer_and_execute(host_info, local_file_path, remote_file_path, commands_to_run):
    """
    jump 서버들을 경유하여 파일을 전송하고 원격 서버에서 명령어를 실행하는 함수.
    (이 함수의 내용은 이전과 동일합니다)
    """
    jump1_user = host_info['jump1']['user']
    jump1_host = host_info['jump1']['host']
    jump1_pass = host_info['jump1']['pass']

    jump2_user = host_info['jump2']['user']
    jump2_host = host_info['jump2']['host']
    jump2_pass = host_info['jump2']['pass']
    jump2_root_pass = host_info['jump2']['root_pass']

    target_user = host_info['target']['user']
    target_host = host_info['target']['host']
    target_pass = host_info['target']['pass']
    target_root_pass = host_info['target']['root_pass']
    
    session = None
    try:
        # 1. Host -> Jump1 접속
        print(f"[*] Connecting to jump1 server: {jump1_user}@{jump1_host}")
        session = pexpect.spawn(f'ssh {jump1_user}@{jump1_host}', encoding='utf-8', timeout=10)
        session.logfile_read = sys.stdout
        
        i = session.expect(['password:', pexpect.EOF, pexpect.TIMEOUT])
        if i == 0:
            session.sendline(jump1_pass)
        else:
            raise Exception("Failed to connect to jump1")

        session.expect(r'$')
        print("[+] Connected to jump1 successfully.")

        # 2. Jump1 -> Jump2 접속
        print(f"[*] Connecting to jump2 server from jump1: {jump2_user}@{jump2_host}")
        session.sendline(f'ssh {jump2_user}@{jump2_host}')
        i = session.expect(['password:', pexpect.EOF, pexpect.TIMEOUT])
        if i == 0:
            session.sendline(jump2_pass)
        else:
            raise Exception("Failed to connect to jump2")
            
        session.expect(r'$')
        print("[+] Connected to jump2 successfully.")

        # 3. Jump2에서 su - 로 root 권한 획득
        print("[*] Switching to root on jump2...")
        session.sendline('su -')
        i = session.expect(['Password:', pexpect.EOF, pexpect.TIMEOUT])
        if i == 0:
            session.sendline(jump2_root_pass)
        else:
            raise Exception("Failed to switch to root on jump2")
        
        session.expect(r'#')
        print("[+] Switched to root on jump2 successfully.")

        # 4. Host의 파일을 Jump2로 전송 (Host -> Jump2)
        print(f"[*] Transferring file from Host to Jump2: {local_file_path}")
        scp_command = (
            f"scp -o StrictHostKeyChecking=no -o UserKnownHostsFile=/dev/null "
            f"-o ProxyCommand='ssh -W %h:%p {jump1_user}@{jump1_host}' "
            f"{local_file_path} {jump2_user}@{jump2_host}:/tmp/temp_file"
        )
        
        scp_session = pexpect.spawn(scp_command, encoding='utf-8', timeout=30)
        scp_session.logfile_read = sys.stdout
        
        scp_session.expect('password:')
        scp_session.sendline(jump1_pass)
        scp_session.expect('password:')
        scp_session.sendline(jump2_pass)
        scp_session.expect(pexpect.EOF)
        scp_session.close()
        print("[+] File transferred to Jump2 successfully.")

        # 5. Jump2(root)에서 Target 서버로 파일 전송 (Jump2 -> Target)
        print(f"[*] Transferring file from Jump2 to Target Server ({target_host})...")
        session.sendline(f'scp /tmp/temp_file {target_user}@{target_host}:/tmp/temp_file')
        i = session.expect(['password:', pexpect.EOF, pexpect.TIMEOUT])
        if i == 0:
            session.sendline(target_pass)
        else:
            raise Exception(f"Failed to scp file to {target_host}")
        session.expect(r'#')
        print(f"[+] File transferred to {target_host} successfully.")

        # 6. Jump2에서 Target 서버로 SSH 접속 및 root 권한 획득
        print(f"[*] Connecting to target server from jump2: {target_user}@{target_host}")
        session.sendline(f'ssh {target_user}@{target_host}')
        i = session.expect(['password:', pexpect.EOF, pexpect.TIMEOUT])
        if i == 0:
            session.sendline(target_pass)
        else:
            raise Exception(f"Failed to connect to target server {target_host}")
        session.expect(r'$')
        print(f"[+] Connected to {target_host} successfully.")

        print(f"[*] Switching to root on {target_host}...")
        session.sendline('su -')
        i = session.expect(['Password:', pexpect.EOF, pexpect.TIMEOUT])
        if i == 0:
            session.sendline(target_root_pass)
        else:
            raise Exception(f"Failed to switch to root on {target_host}")
        session.expect(r'#')
        print(f"[+] Switched to root on {target_host} successfully.")
        
        # 7. Target 서버(root)에서 파일 최종 위치로 이동 및 명령어 실행
        print(f"[*] Moving file to final destination on {target_host} and executing commands...")
        session.sendline(f'mv /tmp/temp_file {remote_file_path}')
        session.expect(r'#')
        
        for command in commands_to_run:
            print(f"[*] Executing: {command}")
            session.sendline(command)
            session.expect(r'#')
            print(f"[+] Command executed successfully on {target_host}.")

        print(f"[*] All tasks completed successfully for {target_host}.")

    except Exception as e:
        print(f"An error occurred: {e}")
        if session:
            print("---" + "Session Buffer" + "---")
            print(session.before)
    finally:
        if session:
            session.close()

if __name__ == "__main__":
    # .env 파일에서 환경 변수 로드
    load_dotenv()

    # 환경 변수에서 설정 값 가져오기
    jump1_pass = os.getenv('JUMP1_PASS')
    jump2_pass = os.getenv('JUMP2_PASS')
    jump2_root_pass = os.getenv('JUMP2_ROOT_PASS')
    
    # --- 공통 설정 ---
    LOCAL_FILE = os.getenv('LOCAL_FILE_PATH')
    REMOTE_FILE = os.getenv('REMOTE_FILE_PATH')

    # --- Server1 정보 ---
    server1_info = {
        'jump1': {'host': os.getenv('JUMP1_HOST'), 'user': os.getenv('JUMP1_USER'), 'pass': jump1_pass},
        'jump2': {'host': os.getenv('JUMP2_HOST'), 'user': os.getenv('JUMP2_USER'), 'pass': jump2_pass, 'root_pass': jump2_root_pass},
        'target': {'host': os.getenv('SERVER1_HOST'), 'user': os.getenv('SERVER1_USER'), 'pass': os.getenv('SERVER1_PASS'), 'root_pass': os.getenv('SERVER1_ROOT_PASS')}
    }
    
    # --- Server2 정보 ---
    server2_info = {
        'jump1': {'host': os.getenv('JUMP1_HOST'), 'user': os.getenv('JUMP1_USER'), 'pass': jump1_pass},
        'jump2': {'host': os.getenv('JUMP2_HOST'), 'user': os.getenv('JUMP2_USER'), 'pass': jump2_pass, 'root_pass': jump2_root_pass},
        'target': {'host': os.getenv('SERVER2_HOST'), 'user': os.getenv('SERVER2_USER'), 'pass': os.getenv('SERVER2_PASS'), 'root_pass': os.getenv('SERVER2_ROOT_PASS')}
    }

    # --- 각 서버에서 실행할 명령어 ---
    server1_commands = [
        'echo "Commands for server1"',
        'systemctl restart my_app_on_server1',
        'ls -l /opt/app/'
    ]
    
    server2_commands = [
        'echo "Commands for server2"',
        'systemctl restart my_app_on_server2',
        'ls -l /opt/app/'
    ]

    # 필수 환경 변수가 모두 설정되었는지 확인
    required_vars = [var for var in server1_info.values()] + [var for var in server2_info.values()]
    if any(val is None for info in required_vars for val in info.values()):
        print("Error: One or more required environment variables are not set in the .env file.")
        sys.exit(1)

    # ==================================================================
    # 스크립트 실행
    # ==================================================================
    
    print("\nStarting deployment for Server 1...")
    transfer_and_execute(server1_info, LOCAL_FILE, REMOTE_FILE, server1_commands)
    
    print("\n" + "--------------------------------------------------" + "\n")
    
    print("Starting deployment for Server 2...")
    transfer_and_execute(server2_info, LOCAL_FILE, REMOTE_FILE, server2_commands)

    print("\nAll deployments finished.")
