from http.server import HTTPServer, BaseHTTPRequestHandler
import json
import urllib.parse
import os
import db

class RequestHandler(BaseHTTPRequestHandler):
    def send_json(self, data, status=200):
        self.send_response(status)
        self.send_header('Content-Type', 'application/json; charset=utf-8')
        self.send_header('Access-Control-Allow-Origin', '*')
        self.send_header('Access-Control-Allow-Methods', 'GET, POST, DELETE, OPTIONS')
        self.send_header('Access-Control-Allow-Headers', 'Content-Type')
        self.end_headers()
        self.wfile.write(json.dumps(data, ensure_ascii=False).encode('utf-8'))

    def send_static(self, filename, content_type):
        try:
            with open(filename, 'rb') as f:
                content = f.read()
            self.send_response(200)
            self.send_header('Content-Type', content_type)
            self.end_headers()
            self.wfile.write(content)
        except FileNotFoundError:
            self.send_response(404)
            self.end_headers()
            self.wfile.write(b'Not Found')

    def do_OPTIONS(self):
        self.send_response(200)
        self.send_header('Access-Control-Allow-Origin', '*')
        self.send_header('Access-Control-Allow-Methods', 'GET, POST, DELETE, OPTIONS')
        self.send_header('Access-Control-Allow-Headers', 'Content-Type')
        self.end_headers()

    def do_GET(self):
        path = urllib.parse.urlparse(self.path)
        if path.path == '/':
            self.send_static('index.html', 'text/html; charset=utf-8')
        elif path.path == '/app.js':
            self.send_static('app.js', 'application/javascript; charset=utf-8')
        elif path.path == '/style.css':
            self.send_static('style.css', 'text/css; charset=utf-8')
        elif path.path == '/api/teams':
            teams = db.get_all_teams()
            self.send_json(teams)
        elif path.path == '/api/games':
            games = db.get_all_games()
            self.send_json(games)
        elif path.path == '/api/standings':
            standings = db.calculate_standings()
            self.send_json(standings)
        elif path.path.startswith('/api/team/'):
            team_id = int(path.path.split('/')[-1])
            history = db.get_team_history(team_id)
            self.send_json(history)
        else:
            self.send_response(404)
            self.end_headers()

    def do_POST(self):
        path = urllib.parse.urlparse(self.path)
        content_length = int(self.headers.get('Content-Length', 0))
        body = self.rfile.read(content_length)
        data = json.loads(body.decode('utf-8'))

        if path.path == '/api/teams':
            team_id = db.add_team(
                data['name'],
                data.get('players', []),
                data.get('home_region', '')
            )
            if team_id:
                self.send_json({'success': True, 'id': team_id})
            else:
                self.send_json({'success': False, 'error': '队名已存在'}, 400)
        elif path.path == '/api/games':
            game_id, error = db.add_game(
                data['home_team_id'],
                data['away_team_id'],
                data['game_date'],
                data['home_score'],
                data['away_score'],
                data['game_type'])
            if error:
                self.send_json({'success': False, 'error': error}, 400)
            else:
                self.send_json({'success': True, 'id': game_id})
        else:
            self.send_response(404)
            self.end_headers()

    def do_DELETE(self):
        path = urllib.parse.urlparse(self.path)
        if path.path.startswith('/api/teams/'):
            team_id = int(path.path.split('/')[-1])
            db.delete_team(team_id)
            self.send_json({'success': True})
        elif path.path.startswith('/api/games/'):
            game_id = int(path.path.split('/')[-1])
            db.delete_game(game_id)
            self.send_json({'success': True})
        else:
            self.send_response(404)
            self.end_headers()

if __name__ == '__main__':
    db.init_db()
    server = HTTPServer(('localhost', 7600), RequestHandler)
    print('Server running at http://localhost:7600')
    server.serve_forever()
