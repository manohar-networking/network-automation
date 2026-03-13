#!/usr/bin/env python3
"""
Auto Interface Recovery Script for Cisco IOS

This script connects to a Cisco router using SSH with Paramiko,
checks for configured interfaces that are administratively down,
and automatically brings them up using 'no shutdown'.

Author: Manohar
"""

import re
import socket
import time
import paramiko

# =========================
# Device Credentials
# =========================
from getpass import getpass

HOST = input("Enter device IP: ")
USERNAME = input("Username: ")
PASSWORD = getpass("Password: ")
ENABLE_PASSWORD = getpass("Enable Password: ")

# =========================
# Legacy SSH Algorithms
# Required for older Cisco IOS images
# =========================
CIPHERS = ["aes128-cbc", "aes192-cbc", "aes256-cbc", "3des-cbc"]
KEX_ALGORITHMS = ["diffie-hellman-group14-sha1", "diffie-hellman-group1-sha1"]
KEY_TYPES = ["ssh-rsa"]

# Match common Cisco interface names
INTERFACE_REGEX = re.compile(
    r"^(GigabitEthernet|FastEthernet|Ethernet|Serial|TenGigabitEthernet|Port-channel)\S*$"
)


def open_ssh_shell():
    """
    Open an interactive SSH shell session to the Cisco IOS device.
    Returns:
        transport (paramiko.Transport): SSH transport object
        channel (paramiko.Channel): Interactive shell channel
    """
    sock = socket.create_connection((HOST, 22), timeout=10)
    transport = paramiko.Transport(sock)

    security = transport.get_security_options()
    security.ciphers = CIPHERS
    security.kex = KEX_ALGORITHMS
    security.key_types = KEY_TYPES

    transport.connect(username=USERNAME, password=PASSWORD)

    channel = transport.open_session()
    channel.get_pty(width=200, height=50)
    channel.invoke_shell()

    time.sleep(1)
    if channel.recv_ready():
        channel.recv(9999)  # Clear login banner

    return transport, channel


def send_command(channel, command, wait_time=0.5):
    """
    Send a command to the device shell.
    """
    channel.send(command + "\n")
    time.sleep(wait_time)


def read_until_prompt(channel, prompt_end=b"#", timeout=5):
    """
    Read command output until the device prompt is seen or timeout occurs.
    """
    output = b""
    start_time = time.time()

    while time.time() - start_time < timeout:
        if channel.recv_ready():
            output += channel.recv(9999)
            if output.strip().endswith(prompt_end):
                break
        else:
            time.sleep(0.1)

    return output.decode(errors="ignore").replace("\r", "")


def enter_enable_mode(channel):
    """
    Enter privileged EXEC mode.
    """
    send_command(channel, "enable")
    time.sleep(0.5)

    if channel.recv_ready():
        output = channel.recv(9999).decode(errors="ignore")
        if "Password" in output:
            send_command(channel, ENABLE_PASSWORD)
            time.sleep(0.5)


def get_interface_summary(channel):
    """
    Run 'show ip interface brief' and return the output.
    """
    send_command(channel, "terminal length 0")
    send_command(channel, "show ip interface brief")
    return read_until_prompt(channel)


def find_admin_down_interfaces(show_output):
    """
    Find configured interfaces that are administratively down.

    Conditions:
    - Interface name must match known Cisco interface types
    - IP address must not be 'unassigned'
    - Status must contain 'administratively down'
    """
    interfaces_to_fix = []

    for line in show_output.splitlines():
        line = line.strip()
        if not line:
            continue

        parts = line.split()
        if len(parts) < 6:
            continue

        interface_name = parts[0]
        ip_address = parts[1].lower()

        if not INTERFACE_REGEX.match(interface_name):
            continue

        if ip_address == "unassigned":
            continue

        status_tokens = [token.lower() for token in parts[4:-1]]

        if "administratively" in status_tokens and "down" in status_tokens:
            interfaces_to_fix.append(interface_name)

    return sorted(set(interfaces_to_fix))


def recover_interfaces(channel, interfaces):
    """
    Apply 'no shutdown' to all detected administratively down interfaces.
    """
    enter_enable_mode(channel)
    send_command(channel, "configure terminal")

    for interface_name in interfaces:
        send_command(channel, f"interface {interface_name}")
        send_command(channel, "no shutdown")

    send_command(channel, "end")
    send_command(channel, "write memory", wait_time=2)


def main():
    """
    Main program flow.
    """
    print("\n=== Cisco Auto Interface Recovery ===")

    try:
        transport, channel = open_ssh_shell()

        before_output = get_interface_summary(channel)
        print("\n--- Interface Status Before Recovery ---")
        print(before_output)

        admin_down_interfaces = find_admin_down_interfaces(before_output)

        if not admin_down_interfaces:
            print("\nNo configured administratively down interfaces were found.")
            transport.close()
            return

        print(f"\nInterfaces to recover: {admin_down_interfaces}")
        print("Applying 'no shutdown'...")

        recover_interfaces(channel, admin_down_interfaces)

        time.sleep(2)

        after_output = get_interface_summary(channel)
        print("\n--- Interface Status After Recovery ---")
        print(after_output)

        transport.close()
        print("\n=== Recovery Completed Successfully ===")

    except Exception as error:
        print(f"\nError: {error}")


if __name__ == "__main__":
    main()