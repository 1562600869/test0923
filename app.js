const API_BASE = '';

document.addEventListener('DOMContentLoaded', function() {
    initTabs();
    loadTeams();
    loadGames();
    loadStandings();
    setTodayDate();
});

function initTabs() {
    const tabs = document.querySelectorAll('.tab-btn');
    tabs.forEach(tab => {
        tab.addEventListener('click', () => {
            tabs.forEach(t => t.classList.remove('active'));
            tab.classList.add('active');
            
            document.querySelectorAll('.tab-content').forEach(content => {
                content.classList.remove('active');
            });
            document.getElementById(tab.dataset.tab).classList.add('active');
            
            if (tab.dataset.tab === 'standings') {
                loadStandings();
            }
        });
    });
}

async function loadTeams() {
    const response = await fetch(`${API_BASE}/api/teams`);
    const teams = await response.json();
    
    const listContainer = document.getElementById('teams-list');
    listContainer.innerHTML = '';
    
    teams.forEach(team => {
        const players = [team.player1, team.player2, team.player3].filter(p => p).join(', ');
        
        const card = document.createElement('div');
        card.className = 'team-card';
        card.innerHTML = `
            <div class="team-header">
                <h3>${team.name}</h3>
                <button class="btn-delete" onclick="deleteTeam(${team.id})">×</button>
            </div>
            <p class="team-region">📍 ${team.home_region || '未设置'}</p>
            <p class="team-players">👥 ${players || '暂无队员'}</p>
        `;
        listContainer.appendChild(card);
    });
    
    updateTeamSelects(teams);
}

function updateTeamSelects(teams) {
    const homeSelect = document.getElementById('game-home-team');
    const awaySelect = document.getElementById('game-away-team');
    const historySelect = document.getElementById('history-team-select');
    
    const options = teams.map(t => `<option value="${t.id}">${t.name}</option>`).join('');
    
    homeSelect.innerHTML = '<option value="">选择主队</option>' + options;
    awaySelect.innerHTML = '<option value="">选择客队</option>' + options;
    historySelect.innerHTML = '<option value="">选择队伍查看历史</option>' + options;
}

async function deleteTeam(teamId) {
    if (confirm('确定要删除这个队伍吗？相关比赛记录也会被删除。')) {
        await fetch(`${API_BASE}/api/teams/${teamId}`, { method: 'DELETE' });
        loadTeams();
        loadGames();
        loadStandings();
    }
}

function showTeamModal() {
    document.getElementById('team-modal').style.display = 'flex';
    document.getElementById('team-form').reset();
}

function closeTeamModal() {
    document.getElementById('team-modal').style.display = 'none';
}

async function addTeam(event) {
    event.preventDefault();
    
    const name = document.getElementById('team-name').value;
    const homeRegion = document.getElementById('team-region').value;
    const players = [
        document.getElementById('player1').value,
        document.getElementById('player2').value,
        document.getElementById('player3').value
    ].filter(p => p);
    
    const response = await fetch(`${API_BASE}/api/teams`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ name, home_region: homeRegion, players })
    });
    
    const result = await response.json();
    if (result.success) {
        closeTeamModal();
        loadTeams();
    } else {
        alert(result.error || '添加失败');
    }
}

function setTodayDate() {
    const today = new Date().toISOString().split('T')[0];
    document.getElementById('game-date').value = today;
}

function showGameModal() {
    document.getElementById('game-modal').style.display = 'flex';
    document.getElementById('game-form').reset();
    setTodayDate();
}

function closeGameModal() {
    document.getElementById('game-modal').style.display = 'none';
}

async function addGame(event) {
    event.preventDefault();
    
    const homeTeamId = document.getElementById('game-home-team').value;
    const awayTeamId = document.getElementById('game-away-team').value;
    
    if (homeTeamId === awayTeamId) {
        alert('主队和客队不能相同');
        return;
    }
    
    const game = {
        home_team_id: parseInt(homeTeamId),
        away_team_id: parseInt(awayTeamId),
        home_score: parseInt(document.getElementById('game-home-score').value),
        away_score: parseInt(document.getElementById('game-away-score').value),
        game_date: document.getElementById('game-date').value,
        game_type: document.getElementById('game-type').value
    };
    
    await fetch(`${API_BASE}/api/games`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify(game)
    });
    
    closeGameModal();
    loadGames();
    loadStandings();
}

async function loadGames() {
    const response = await fetch(`${API_BASE}/api/games`);
    const games = await response.json();
    
    const container = document.getElementById('games-list');
    
    if (games.length === 0) {
        container.innerHTML = '<p class="empty-state">暂无比赛记录</p>';
        return;
    }
    
    let html = '<table class="data-table"><thead><tr><th>日期</th><th>主队</th><th>比分</th><th>客队</th><th>类型</th><th>操作</th></tr></thead><tbody>';
    
    games.forEach(game => {
        const homeWin = game.home_score > game.away_score;
        const awayWin = game.away_score > game.home_score;
        
        html += `
            <tr>
                <td>${game.game_date}</td>
                <td class="${homeWin ? 'winner' : ''}">${game.home_team_name}</td>
                <td class="score">${game.home_score} - ${game.away_score}</td>
                <td class="${awayWin ? 'winner' : ''}">${game.away_team_name}</td>
                <td><span class="game-type ${game.game_type}">${game.game_type}</span></td>
                <td><button class="btn-delete" onclick="deleteGame(${game.id})">删除</button></td>
            </tr>
        `;
    });
    
    html += '</tbody></table>';
    container.innerHTML = html;
}

async function deleteGame(gameId) {
    if (confirm('确定要删除这条比赛记录吗？')) {
        await fetch(`${API_BASE}/api/games/${gameId}`, { method: 'DELETE' });
        loadGames();
        loadStandings();
    }
}

async function loadStandings() {
    const response = await fetch(`${API_BASE}/api/standings`);
    const standings = await response.json();
    
    const container = document.getElementById('standings-table');
    
    if (standings.length === 0) {
        container.innerHTML = '<p class="empty-state">暂无积分数据</p>';
        return;
    }
    
    let html = '<table class="data-table"><thead><tr><th>排名</th><th>队伍</th><th>场次</th><th>胜</th><th>负</th><th>平</th><th>积分</th></tr></thead><tbody>';
    
    standings.forEach((team, index) => {
        const rankClass = index === 0 ? 'rank-gold' : index === 1 ? 'rank-silver' : index === 2 ? 'rank-bronze' : '';
        html += `
            <tr class="${rankClass}">
                <td class="rank">${index + 1}</td>
                <td>${team.name}</td>
                <td>${team.games_played}</td>
                <td>${team.wins}</td>
                <td>${team.losses}</td>
                <td>${team.draws}</td>
                <td class="points">${team.points}</td>
            </tr>
        `;
    });
    
    html += '</tbody></table>';
    container.innerHTML = html;
}

async function loadTeamHistory() {
    const teamId = document.getElementById('history-team-select').value;
    const container = document.getElementById('history-list');
    
    if (!teamId) {
        container.innerHTML = '';
        return;
    }
    
    const response = await fetch(`${API_BASE}/api/team/${teamId}`);
    const history = await response.json();
    
    if (history.length === 0) {
        container.innerHTML = '<p class="empty-state">该队伍暂无比赛记录</p>';
        return;
    }
    
    let html = '<table class="data-table"><thead><tr><th>日期</th><th>对手</th><th>比分</th><th>结果</th><th>类型</th></tr></thead><tbody>';
    
    history.forEach(game => {
        const resultClass = game.result === '胜' ? 'result-win' : game.result === '负' ? 'result-loss' : 'result-draw';
        const vsText = game.is_home ? '(主)' : '(客)';
        
        html += `
            <tr>
                <td>${game.game_date}</td>
                <td>${game.opponent} ${vsText}</td>
                <td>${game.team_score} - ${game.opponent_score}</td>
                <td class="${resultClass}">${game.result}</td>
                <td><span class="game-type ${game.game_type}">${game.game_type}</span></td>
            </tr>
        `;
    });
    
    html += '</tbody></table>';
    container.innerHTML = html;
}

window.onclick = function(event) {
    const teamModal = document.getElementById('team-modal');
    const gameModal = document.getElementById('game-modal');
    if (event.target === teamModal) teamModal.style.display = 'none';
    if (event.target === gameModal) gameModal.style.display = 'none';
};
