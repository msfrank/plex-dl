
import getpass
import pathlib
import os
import plexapi
import plexapi.exceptions
import sys
import tempfile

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
    username = sys.argv[1]
    server_name = sys.argv[2]
    playlist_name = sys.argv[3]
    save_dir = os.getcwd()

    password = getpass.getpass(prompt=f"{username}'s Password: ")

    account = login(username, password)
    server = connect_to_server(account, server_name)
    playlist = get_playlist(server, playlist_name)

    playlist_items = playlist.items()
    if len(playlist_items) == 0:
        print(f"playlist {playlist_name} is empty")
        return

    print(f"found {len(playlist_items)} items in {playlist_name}:")
    for item in playlist_items:
        print(f" - {item.title}")

    item = playlist_items[0]
    working_dir = download_item(item, save_dir)
    playlist.removeItems([item])

    final_dir = pathlib.Path(working_dir).with_suffix('')
    os.rename(working_dir, final_dir)


if __name__ == "__main__":
    try:
        main()
    except AppError as e:
        print(str(e)) 
