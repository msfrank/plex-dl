
import argparse
import getpass
import pathlib
import os
import plexapi
import plexapi.exceptions
import sys
import tempfile
import time

from plexapi.myplex import MyPlexAccount

class AppError(Exception):
    def __init__(self, s):
        super().__init__(s)


def login(username, password):
    try:
        print(f"logging in to plex as {username}")
        return MyPlexAccount(username, password)
    except plexapi.exceptions.BadRequest:
        raise AppError(f"failed to login as '{username}': password is missing or incorrect")
    except plexapi.exceptions.Unauthorized:
        raise AppError(f"failed to login as '{username}': user could not be authenticated")


def connect_to_server(account, server_name):
    try:
        print(f"searching for server {server_name}")
        resource = account.resource(server_name)
        print(f"connecting to server {server_name}")
        server = resource.connect()
        print(f"connected to {server.friendlyName} ({server._baseurl})")
        return server
    except Exception as e:
        raise AppError(f"failed to connect to server '{server_name}': {str(e)}")


def get_playlist(server, playlist_name):
    try:
        return server.playlist(playlist_name)
    except plexapi.exceptions.NotFound:
        raise AppError(f"playlist {playlist_name} not found")


def download_item(item, save_dir):
    working_dir = tempfile.mkdtemp(prefix=item.title + ".", suffix='.incomplete', dir=save_dir)
    print(f"downloading {item.title} to {working_dir}")
    item.download(savepath=working_dir) 
    return working_dir
    
def main():
    parser = argparse.ArgumentParser(
        prog='plex-dl',
        description='download media from a remote plex server')
    parser.add_argument('username', help="the Plex username")
    parser.add_argument('server_name', help="the name of the Plex server to connect to")
    parser.add_argument('-p', '--playlist', default='plex-dl',
        help="the name of the playlist on the Plex server to download items from")
    parser.add_argument('-o', '--outputdir', default=os.getcwd(),
        help="the directory to write downloaded items to")
    parser.add_argument('-l', '--limit', type=int, default=1,
        help="the maximum number of items from the playlist to download")
    parser.add_argument('-s', '--sleep', type=int, default=60*5,
        help="sleep for the specified interval before downloading the next item")
    args = parser.parse_args()

    password = getpass.getpass(prompt=f"{args.username}'s Password: ")

    account = login(args.username, password)
    server = connect_to_server(account, args.server_name)
    playlist = get_playlist(server, args.playlist)

    playlist_items = playlist.items()
    if len(playlist_items) == 0:
        print(f"playlist {args.playlist} is empty")
        return

    print(f"found {len(playlist_items)} items in {args.playlist}:")
    for item in playlist_items:
        print(f" - {item.title}")

    num_downloaded = 0
    while len(playlist_items) > 0 and num_downloaded < args.limit:
        item = playlist_items[0]
        playlist_items = playlist_items[1:]

        working_dir = download_item(item, args.outputdir)
        playlist.removeItems([item])
        num_downloaded += 1

        final_dir = pathlib.Path(working_dir).with_suffix('')
        os.rename(working_dir, final_dir)

        if num_downloaded < args.limit:
            print(f"sleeping for {args.sleep} seconds")
            time.sleep(args.sleep)


if __name__ == "__main__":
    try:
        main()
    except AppError as e:
        print(str(e)) 
