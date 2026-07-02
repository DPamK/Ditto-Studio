import sys
import argparse
from ditto_studio.cli.commands.version import cmd_version
from ditto_studio.cli.commands.ping import cmd_ping
from ditto_studio.utils import get_config, configure_logging, get_logger

def main():
    parser = argparse.ArgumentParser(description="Ditto Studio CLI")
    parser.add_argument('--version', action='store_true', help='Show the version of Ditto Studio')
    subparsers = parser.add_subparsers(title='command', dest='command')

    subparsers.add_parser('ping', help='Ping the Ditto Studio core service')
    
    args = parser.parse_args()
    
    if args.version:
        cmd_version(args)
        return
    
    config = get_config()
    configure_logging(config)

    if args.command == 'ping':
        cmd_ping(config)
    else:
        parser.print_help()
        sys.exit(1)

    