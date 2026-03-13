# Cisco Auto Interface Recovery

This project contains a Python automation script that connects to a Cisco IOS device using SSH and automatically detects configured interfaces that are administratively down.

If a configured interface is found in an administratively down state, the script applies `no shutdown` and saves the configuration.

## Features

- Connects to Cisco IOS using SSH
- Supports older Cisco IOS SSH algorithms
- Runs `show ip interface brief`
- Detects configured interfaces that are administratively down
- Applies `no shutdown`
- Saves configuration using `write memory`

## Requirements

- Python 3
- Paramiko

## Installation

Install the required Python package:

```bash
pip install -r requirements.txt