
from fastapi import FastAPI, WebSocket, WebSocketDisconnect
from fastapi.responses import HTMLResponse
import json
import uuid
from typing import Dict, Set

app = FastAPI()

# Хранилище игровых комнат
rooms: Dict[str, dict] = {}

# === СТРАНИЦА ДЛЯ ИГРОКОВ ===
PLAYER_PAGE = """
<!DOCTYPE html>
<html>
<head>
    <title>Крестики-нолики</title>
    <style>
        body {
            font-family: Arial, sans-serif;
            display: flex;
            justify-content: center;
            align-items: center;
            min-height: 100vh;
            background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
            margin: 0;
            padding: 20px;
        }
        .container {
            background: white;
            border-radius: 20px;
            padding: 30px;
            text-align: center;
            box-shadow: 0 10px 40px rgba(0,0,0,0.2);
        }
        .board {
            display: grid;
            grid-template-columns: repeat(3, 100px);
            grid-template-rows: repeat(3, 100px);
            gap: 5px;
            background: #333;
            margin: 20px auto;
        }
        .cell {
            background: white;
            display: flex;
            align-items: center;
            justify-content: center;
            font-size: 48px;
            font-weight: bold;
            cursor: pointer;
            transition: background 0.2s;
        }
        .cell:hover {
            background: #f0f0f0;
        }
        .cell.disabled {
            cursor: not-allowed;
            opacity: 0.7;
        }
        .status {
            font-size: 20px;
            margin: 15px 0;
            padding: 10px;
            border-radius: 10px;
        }
        .waiting {
            background: #ffeaa7;
            color: #d63031;
        }
        .your-turn {
            background: #55efc4;
            color: #006266;
        }
        .opponent-turn {
            background: #dfe6e9;
            color: #636e72;
        }
        .winner {
            background: #00b894;
            color: white;
        }
        button {
            background: #667eea;
            color: white;
            border: none;
            padding: 10px 20px;
            border-radius: 10px;
            cursor: pointer;
            margin-top: 10px;
        }
        input {
            padding: 10px;
            margin: 10px;
            border: 2px solid #ddd;
            border-radius: 10px;
            font-size: 16px;
        }
    </style>
</head>
<body>
    <div class="container" id="joinScreen">
        <h1>🎮 Крестики-нолики</h1>
        <input type="text" id="playerName" placeholder="Ваше имя">
        <br>
        <input type="text" id="roomCode" placeholder="Код комнаты (или оставьте пустым для создания)">
        <br>
        <button onclick="joinOrCreate()">Играть!</button>
    </div>
    
    <div class="container" id="gameScreen" style="display:none;">

    <div id="roomCodeDisplay" style="background:#f0f0f0; padding:15px; border-radius:10px; margin:15px 0; display:none;">
        <div style="font-size:20px; font-weight:bold;">🔑 Код комнаты:</div>
        <div id="roomCodeValue" style="font-size:32px; font-weight:bold; color:#667eea; letter-spacing:2px; margin:10px 0;"></div>
        <div style="font-size:12px; color:#666;">📱 Отправьте этот код другу, чтобы он присоединился!</div>
    </div>




        <h2>Игрок <span id="mySymbol">?</span></h2>
        <div class="board" id="board">
            <!-- 9 клеток будут созданы через JS -->
        </div>
        <div class="status" id="status">Подключение...</div>
        <div id="opponentInfo"></div>
        <button onclick="resetGame()">🔄 Новая игра</button>
        <button onclick="leaveRoom()">🚪 Выйти из комнаты</button>
    </div>
    
    <script>
        let ws = null;
        let roomId = null;
        let playerName = null;
        let mySymbol = null;  // 'X' или 'O'
        let currentBoard = Array(9).fill(null);
        let gameActive = true;
        
        function joinOrCreate() {
            playerName = document.getElementById('playerName').value;
            let roomInput = document.getElementById('roomCode').value;
            
            if (!playerName) {
                alert('Введите ваше имя!');
                return;
            }
            
            // Если код комнаты введён - подключаемся, если нет - создаём новую
            if (roomInput) {
                roomId = roomInput;
            } else {
                roomId = null;
            }
            
            connectWebSocket();
        }
        
        function connectWebSocket() {
            // Определяем протокол: wss для HTTPS, ws для HTTP
            const protocol = window.location.protocol === 'https:' ? 'wss://' : 'ws://';
            
            // Подключаемся к серверу
            ws = new WebSocket(`${protocol}${window.location.host}/ws_tic_tac_toe/${roomId || 'new'}/${playerName}`);
            
            ws.onopen = () => {
                console.log('Подключено к серверу');
            };
            
            ws.onmessage = (event) => {
                const data = JSON.parse(event.data);
                console.log('Получено:', data);
                handleServerMessage(data);
            };
            
            ws.onerror = (error) => {
                console.error('Ошибка:', error);
                alert('Ошибка подключения к серверу');
            };
            
            ws.onclose = () => {
                console.log('Соединение закрыто');
                document.getElementById('status').innerHTML = '❌ Соединение потеряно. Обновите страницу.';
            };
        }
        
        function handleServerMessage(data) {
            switch(data.type) {
                case 'room_created':
                    roomId = data.room_id;
                    mySymbol = 'X';
                    document.getElementById('joinScreen').style.display = 'none';
                    document.getElementById('gameScreen').style.display = 'block';
                    document.getElementById('mySymbol').textContent = mySymbol;

                    document.getElementById('roomCodeDisplay').style.display = 'block';
                    document.getElementById('roomCodeValue').textContent = roomId;

                    document.getElementById('status').innerHTML = '⏳ Ожидание второго игрока...';
                    document.getElementById('status').className = 'status waiting';
                    createBoard();
                    break;
                    
                case 'game_start':
                    roomId = data.room_id;
                    mySymbol = data.your_symbol;
                    document.getElementById('roomCodeDisplay').style.display = 'none';
                    document.getElementById('joinScreen').style.display = 'none';
                    document.getElementById('gameScreen').style.display = 'block';
                    document.getElementById('mySymbol').textContent = mySymbol;
                    document.getElementById('opponentInfo').innerHTML = `Противник: ${data.opponent_name}`;
                    createBoard();
                    updateGameState(data.board);
                    
                    if (data.your_turn) {
                        document.getElementById('status').innerHTML = '🎯 Ваш ход!';
                        document.getElementById('status').className = 'status your-turn';
                    } else {
                        document.getElementById('status').innerHTML = '⏳ Ход соперника...';
                        document.getElementById('status').className = 'status opponent-turn';
                    }
                    break;
                    
                case 'game_update':
                    updateGameState(data.board);
                    if (data.your_turn) {
                        document.getElementById('status').innerHTML = '🎯 Ваш ход!';
                        document.getElementById('status').className = 'status your-turn';
                    } else {
                        document.getElementById('status').innerHTML = '⏳ Ход соперника...';
                        document.getElementById('status').className = 'status opponent-turn';
                    }
                    break;
                    
                case 'game_over':
                    updateGameState(data.board);
                    gameActive = false;
                    if (data.winner === mySymbol) {
                        document.getElementById('status').innerHTML = '🏆 ВЫ ПОБЕДИЛИ! 🏆';
                        document.getElementById('status').className = 'status winner';
                    } else if (data.winner === 'draw') {
                        document.getElementById('status').innerHTML = '🤝 НИЧЬЯ! 🤝';
                        document.getElementById('status').className = 'status';
                    } else {
                        document.getElementById('status').innerHTML = `😢 ${data.winner} победил. Попробуйте ещё раз!`;
                        document.getElementById('status').className = 'status';
                    }
                    break;
                    
                case 'player_left':
                    document.getElementById('status').innerHTML = '🚪 Соперник покинул игру. Ожидание нового игрока...';
                    document.getElementById('status').className = 'status waiting';
                    gameActive = false;
                    break;
                    
                case 'reset_game':
                    gameActive = true;
                    updateGameState(data.board);
                    if (data.your_turn) {
                        document.getElementById('status').innerHTML = '🎯 Новая игра! Ваш ход!';
                        document.getElementById('status').className = 'status your-turn';
                    } else {
                        document.getElementById('status').innerHTML = '🔄 Новая игра! Ход соперника...';
                        document.getElementById('status').className = 'status opponent-turn';
                    }
                    break;
            }
        }
        
        function createBoard() {
            const boardDiv = document.getElementById('board');
            boardDiv.innerHTML = '';
            for (let i = 0; i < 9; i++) {
                const cell = document.createElement('div');
                cell.className = 'cell';
                cell.dataset.index = i;
                cell.onclick = () => makeMove(i);
                boardDiv.appendChild(cell);
            }
        }
        
        function updateGameState(board) {
            currentBoard = board;
            const cells = document.querySelectorAll('.cell');
            for (let i = 0; i < 9; i++) {
                cells[i].textContent = board[i] || '';
                if (board[i]) {
                    cells[i].classList.add('disabled');
                } else {
                    cells[i].classList.remove('disabled');
                }
            }
        }
        
        function makeMove(index) {
            if (!gameActive) {
                alert('Игра окончена! Начните новую игру.');
                return;
            }
            
            if (currentBoard[index]) {
                alert('Эта клетка уже занята!');
                return;
            }
            
            // Отправляем ход на сервер
            ws.send(JSON.stringify({
                type: 'move',
                position: index
            }));
        }
        
        function resetGame() {
            ws.send(JSON.stringify({
                type: 'reset'
            }));
        }
        
        function leaveRoom() {
            ws.send(JSON.stringify({
                type: 'leave'
            }));
            ws.close();
            location.reload();
        }


        
    </script>
</body>
</html>
"""

@app.get("/")
async def game_page():
    return HTMLResponse(PLAYER_PAGE)

# === WEB SOCKET ДЛЯ ИГРЫ В КРЕСТИКИ-НОЛИКИ ===
@app.websocket("/ws_tic_tac_toe/{room_id}/{player_name}")
async def websocket_tic_tac_toe(websocket: WebSocket, room_id: str, player_name: str):
    await websocket.accept()
    
    # Обработка создания новой комнаты
    if room_id == "new" or room_id == "null":
        room_id = str(uuid.uuid4())[:6]
        rooms[room_id] = {
            "players": {},           # {имя: websocket}
            "player_symbols": {},    # {имя: 'X' или 'O'}
            "board": [None] * 9,     # игровое поле
            "current_turn": None,    # 'X' или 'O'
            "game_active": False,
            "winner": None,
            "player_names": []       # список имён для порядка
        }
        print(f"🎮 Создана новая комната {room_id} игроком {player_name}")
    
    # Проверяем существование комнаты
    if room_id not in rooms:
        await websocket.close()
        return
    
    room = rooms[room_id]
    
    # Добавляем игрока в комнату
    if player_name in room["players"]:
        await websocket.send_json({"type": "error", "message": "Имя уже занято"})
        await websocket.close()
        return
    
    # Назначаем символ (X - первый, O - второй)
    symbol = 'X' if len(room["players"]) == 0 else 'O'
    
    room["players"][player_name] = websocket
    room["player_symbols"][player_name] = symbol
    room["player_names"].append(player_name)
    
    print(f"👤 Игрок {player_name} присоединился к комнате {room_id} как {symbol}")
    
    # Если это первый игрок
    if len(room["players"]) == 1:
        await websocket.send_json({
            "type": "room_created",
            "room_id": room_id,
            "your_symbol": symbol
        })
        print(f"📢 Игроку {player_name} отправлен код комнаты: {room_id}")
    
    # Если это второй игрок - начинаем игру
    elif len(room["players"]) == 2:
        room["game_active"] = True
        room["current_turn"] = 'X'  # X ходит первым
        room["board"] = [None] * 9
        room["winner"] = None
        
        # Получаем имена игроков
        player_names = list(room["players"].keys())
        player1 = player_names[0]
        player2 = player_names[1]
        
        # Отправляем каждому игроку информацию о начале игры
        for name, ws in room["players"].items():
            await ws.send_json({
                "type": "game_start",
                "room_id": room_id,
                "your_symbol": room["player_symbols"][name],
                "opponent_name": player1 if name == player2 else player2,
                "board": room["board"],
                "your_turn": (room["current_turn"] == room["player_symbols"][name])
            })
        
        print(f"🚀 Игра в комнате {room_id} началась! {player1} (X) vs {player2} (O)")
    
    # Если третий игрок - отказываем
    else:
        await websocket.send_json({"type": "error", "message": "Комната полна (максимум 2 игрока)"})
        await websocket.close()
        return
    
    # Обработка сообщений от игрока
    try:
        while True:
            data = await websocket.receive_json()
            
            if data.get("type") == "move":
                position = data.get("position")
                current_player_name = player_name
                current_player_symbol = room["player_symbols"][current_player_name]
                
                # Проверяем, можно ли сделать ход
                if not room["game_active"]:
                    await websocket.send_json({"type": "error", "message": "Игра не активна"})
                    continue
                
                if room["winner"] is not None:
                    await websocket.send_json({"type": "error", "message": "Игра уже окончена"})
                    continue
                
                if room["current_turn"] != current_player_symbol:
                    await websocket.send_json({"type": "error", "message": "Сейчас не ваш ход"})
                    continue
                
                if room["board"][position] is not None:
                    await websocket.send_json({"type": "error", "message": "Клетка уже занята"})
                    continue
                
                # Делаем ход
                room["board"][position] = current_player_symbol
                print(f"🎯 {current_player_name} ({current_player_symbol}) сходил на позицию {position}")
                
                # Проверяем победу
                winner = check_winner(room["board"])
                is_draw = check_draw(room["board"])
                
                if winner:
                    room["game_active"] = False
                    room["winner"] = winner
                    
                    # Отправляем результат всем
                    for name, ws in room["players"].items():
                        await ws.send_json({
                            "type": "game_over",
                            "board": room["board"],
                            "winner": winner
                        })
                    print(f"🏆 Победитель в комнате {room_id}: {winner}")
                    
                elif is_draw:
                    room["game_active"] = False
                    
                    for name, ws in room["players"].items():
                        await ws.send_json({
                            "type": "game_over",
                            "board": room["board"],
                            "winner": "draw"
                        })
                    print(f"🤝 Ничья в комнате {room_id}")
                    
                else:
                    # Меняем очередь хода
                    room["current_turn"] = 'O' if room["current_turn"] == 'X' else 'X'
                    
                    # Отправляем обновление всем игрокам
                    for name, ws in room["players"].items():
                        await ws.send_json({
                            "type": "game_update",
                            "board": room["board"],
                            "your_turn": (room["current_turn"] == room["player_symbols"][name])
                        })
            
            elif data.get("type") == "reset":
                # Сброс игры (если оба игрока согласны - можно усложнить)
                room["board"] = [None] * 9
                room["current_turn"] = 'X'
                room["game_active"] = True
                room["winner"] = None
                
                for name, ws in room["players"].items():
                    await ws.send_json({
                        "type": "reset_game",
                        "board": room["board"],
                        "your_turn": (room["current_turn"] == room["player_symbols"][name])
                    })
                print(f"🔄 Игра в комнате {room_id} сброшена")
            
            elif data.get("type") == "leave":
                print(f"🚪 Игрок {player_name} покинул комнату {room_id}")
                break
                
    except WebSocketDisconnect:
        print(f"⚠️ Игрок {player_name} отключился из комнаты {room_id}")
    
    finally:
        # Очистка при отключении
        if room_id in rooms:
            if player_name in room["players"]:
                del room["players"][player_name]
                del room["player_symbols"][player_name]
                if player_name in room["player_names"]:
                    room["player_names"].remove(player_name)
            
            # Уведомляем другого игрока
            for name, ws in room["players"].items():
                try:
                    await ws.send_json({
                        "type": "player_left",
                        "message": f"Игрок {player_name} покинул игру"
                    })
                except:
                    pass
            
            # Если комната пуста - удаляем её
            if len(room["players"]) == 0:
                del rooms[room_id]
                print(f"🗑️ Комната {room_id} удалена (пуста)")

# === ФУНКЦИИ ПРОВЕРКИ ПОБЕДЫ ===
def check_winner(board):
    """Проверяет, есть ли победитель"""
    win_combinations = [
        [0, 1, 2], [3, 4, 5], [6, 7, 8],  # горизонтали
        [0, 3, 6], [1, 4, 7], [2, 5, 8],  # вертикали
        [0, 4, 8], [2, 4, 6]              # диагонали
    ]
    
    for combo in win_combinations:
        if (board[combo[0]] is not None and 
            board[combo[0]] == board[combo[1]] == board[combo[2]]):
            return board[combo[0]]
    return None

def check_draw(board):
    """Проверяет, ничья ли"""
    return all(cell is not None for cell in board)

# === ЗАПУСК ===
if __name__ == "__main__":
    import uvicorn
    import os
    
    port = int(os.environ.get("PORT", 8080))
    print("🚀 Запуск сервера Крестики-нолики...")
    print(f"📱 Сервер запущен на порту {port}")
    print("🎮 Правила:")
    print("   1. Первый игрок создаёт комнату и получает код")
    print("   2. Второй игрок вводит код комнаты и подключается")
    print("   3. Игра начинается автоматически!")
    uvicorn.run(app, host="0.0.0.0", port=port)