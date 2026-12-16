const endpoint = document.querySelector('meta[name="leaderboard-api"]').content;
const playersBody = document.querySelector('#players');
const emptyMessage = document.querySelector('#empty');
const connection = document.querySelector('#connection');
const generatedTime = document.querySelector('#generated-at');
const updateNotice = document.querySelector('#update-notice');
const formatScore = new Intl.NumberFormat('vi-VN');
const formatTime = new Intl.DateTimeFormat('vi-VN', { dateStyle: 'short', timeStyle: 'medium' });

const lastUpdateByPlayer = new Map();
let currentRows;
let hasSnapshot = false;
let requestPending = false;

function setConnection(state, label) {
  if (connection.dataset.state === state) return;
  connection.dataset.state = state;
  connection.textContent = label;
}

function renderPlayers(players) {
  const rows = players.map(player => {
    const row = document.createElement('tr');
    row.dataset.playerId = player.playerId;
    row.dataset.updateId = player.updateId;
    row.insertCell().textContent = player.rank;
    const name = row.insertCell();
    name.textContent = player.playerName;
    const id = document.createElement('span');
    id.className = 'player-id';
    id.textContent = player.playerId;
    name.append(id);
    row.insertCell().textContent = formatScore.format(player.score);
    return row;
  });
  playersBody.replaceChildren(...rows);
  emptyMessage.hidden = rows.length > 0;
  emptyMessage.textContent = 'Chưa có người chơi trong bảng xếp hạng.';
}

function showSnapshot({ topPlayers, generatedAt }) {
  const players = topPlayers.slice(0, 10);
  const timestamp = generatedAt === null ? null : new Date(generatedAt);
  if (timestamp === null) {
    generatedTime.removeAttribute('datetime');
    generatedTime.textContent = '—';
  } else if (generatedTime.dateTime !== timestamp.toISOString()) {
    generatedTime.dateTime = timestamp.toISOString();
    generatedTime.textContent = formatTime.format(timestamp);
  }

  const rows = JSON.stringify(players);
  if (currentRows !== rows) {
    renderPlayers(players);
    currentRows = rows;
  }

  const changed = [];
  for (const player of players) {
    if (!player.updateId) continue;
    if (hasSnapshot && lastUpdateByPlayer.get(player.playerId) !== player.updateId) {
      changed.push(player);
    }
    lastUpdateByPlayer.set(player.playerId, player.updateId);
  }
  if (changed.length > 0) {
    updateNotice.textContent = `Điểm mới · ${changed.map(player => player.playerName).join(', ')}`;
    updateNotice.dataset.updateIds = changed.map(player => player.updateId).join(' ');
    updateNotice.dataset.detectedAtMs = Date.now();
  }
  hasSnapshot = true;
}

async function refreshLeaderboard() {
  if (requestPending) return;
  requestPending = true;
  try {
    const response = await fetch(endpoint, { cache: 'no-store', signal: AbortSignal.timeout(5000) });
    if (!response.ok) throw new Error(`HTTP ${response.status}`);
    showSnapshot(await response.json());
    setConnection('online', 'Đã kết nối');
  } catch {
    setConnection('error', 'API chưa phản hồi · Đang thử lại');
    if (!hasSnapshot) emptyMessage.textContent = 'Chưa tải được bảng xếp hạng.';
  } finally {
    requestPending = false;
  }
}

refreshLeaderboard();
setInterval(refreshLeaderboard, 1000);
