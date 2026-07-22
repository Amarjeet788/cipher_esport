document.addEventListener('DOMContentLoaded', () => {
    // 1. Homepage Dynamic Loader
    const tournamentContainer = document.querySelector('.featured-tournaments');
    if (tournamentContainer) {
        fetchTournaments();
    }

    // 2. Tournament Search Bar Filter
    const searchBar = document.querySelector('.search-bar');
    const tournamentCards = document.querySelectorAll('.tournament-grid .tournament-card');

    if (searchBar && tournamentCards.length > 0) {
        searchBar.addEventListener('input', (e) => {
            const searchTerm = e.target.value.toLowerCase().trim();

            tournamentCards.forEach(card => {
                const title = card.querySelector('h3')?.textContent.toLowerCase() || '';
                const gameInfo = card.querySelector('.card-body')?.textContent.toLowerCase() || '';

                if (title.includes(searchTerm) || gameInfo.includes(searchTerm)) {
                    card.style.display = 'flex';
                } else {
                    card.style.display = 'none';
                }
            });
        });
    }

    // 3. Tournament Room Countdown Timer
    initRoomTimer();
});

// Helper function to prevent XSS attacks when dynamically rendering data
function escapeHTML(str) {
    if (!str) return '';
    return String(str)
        .replace(/&/g, '&amp;')
        .replace(/</g, '&lt;')
        .replace(/>/g, '&gt;')
        .replace(/"/g, '&quot;')
        .replace(/'/g, '&#039;');
}

async function fetchTournaments() {
    const container = document.querySelector('.featured-tournaments');
    if (!container) return;

    try {
        const response = await fetch('/api/tournaments');
        if (!response.ok) throw new Error(`HTTP error! status: ${response.status}`);
        
        const tournaments = await response.json();

        if (!tournaments || tournaments.length === 0) {
            container.innerHTML += '<p class="muted" style="text-align:center;">No tournaments scheduled yet.</p>';
            return;
        }

        let html = '<div class="tournament-list">';
        tournaments.slice(0, 3).forEach(tour => {
            const cleanTitle = escapeHTML(tour.title);
            const cleanStatus = escapeHTML(tour.status);
            const cleanGame = escapeHTML(tour.game);
            const cleanFee = escapeHTML(tour.entry_fee);
            const cleanId = encodeURIComponent(tour.id);

            html += `
                <div class="card tournament-card">
                    <div class="card-header">
                        <h3>${cleanTitle}</h3>
                        <span class="badge badge-${cleanStatus.toLowerCase()}">${cleanStatus}</span>
                    </div>
                    <div class="card-body">
                        <p><strong>Game:</strong> ${cleanGame}</p>
                        <p><strong>Fee:</strong> $${cleanFee}</p>
                    </div>
                    <div class="card-footer" style="margin-top:1rem;">
                        <a href="/tournament/${cleanId}" class="btn-small">View Details</a>
                    </div>
                </div>
            `;
        });
        html += '</div>';
        
        container.innerHTML += html;
    } catch (error) {
        console.error('Error fetching tournaments:', error);
    }
}

function initRoomTimer() {
    const timerBox = document.getElementById('room-status-box');
    if (!timerBox) return;

    const startDateStr = timerBox.dataset.startDate;
    const hasRoomDetails = timerBox.dataset.hasRoom === "true";

    if (!hasRoomDetails && startDateStr) {
        // Ensure browser-compatible ISO string format (YYYY-MM-THH:mm:ss)
        const formattedDateStr = startDateStr.replace(' ', 'T');
        const tournamentTime = new Date(formattedDateStr).getTime();
        
        const messageElem = document.getElementById("room-timer-message");
        const timerElem = document.getElementById("room-countdown");

        if (isNaN(tournamentTime)) {
            console.error('Invalid start date provided:', startDateStr);
            return;
        }

        function updateRoomTimer() {
            const now = new Date().getTime();
            const timeDiff = tournamentTime - now; 
            const tenMinutesInMs = 10 * 60 * 1000;

            if (timeDiff <= tenMinutesInMs) {
                // Less than 10 minutes remaining or match started
                messageElem.textContent = "⚡ Room ID & Password can be live at any moment! Keep refreshing page.";
                messageElem.style.color = "#ff4d4d";
                timerElem.textContent = "";
            } else {
                // More than 10 minutes remaining
                const timeUntilTenMin = timeDiff - tenMinutesInMs;
                
                const hours = Math.floor((timeUntilTenMin % (1000 * 60 * 60 * 24)) / (1000 * 60 * 60));
                const minutes = Math.floor((timeUntilTenMin % (1000 * 60 * 60)) / (1000 * 60));
                const seconds = Math.floor((timeUntilTenMin % (1000 * 60)) / 1000);

                messageElem.textContent = "🔒 Room ID & Password will be revealed 10 minutes before start.";
                timerElem.textContent = `Revealing in: ${hours}h ${minutes}m ${seconds}s`;
            }
        }

        updateRoomTimer();
        setInterval(updateRoomTimer, 1000);
    }
}