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
                const title = card.querySelector('h3').textContent.toLowerCase();
                const gameInfo = card.querySelector('.card-body').textContent.toLowerCase();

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

async function fetchTournaments() {
    try {
        const response = await fetch('/api/tournaments');
        const tournaments = await response.json();
        const container = document.querySelector('.featured-tournaments');

        if (!tournaments || tournaments.length === 0) {
            container.innerHTML += '<p class="muted" style="text-align:center;">No tournaments scheduled yet.</p>';
            return;
        }

        let html = '<div class="tournament-list">';
        tournaments.slice(0, 3).forEach(tour => {
            html += `
                <div class="card tournament-card">
                    <div class="card-header">
                        <h3>${tour.title}</h3>
                        <span class="badge badge-${tour.status}">${tour.status}</span>
                    </div>
                    <div class="card-body">
                        <p><strong>Game:</strong> ${tour.game}</p>
                        <p><strong>Fee:</strong> $${tour.entry_fee}</p>
                    </div>
                    <div class="card-footer" style="margin-top:1rem;">
                        <a href="/tournament/${tour.id}" class="btn-small">View Details</a>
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
        const tournamentTime = new Date(startDateStr).getTime();
        const messageElem = document.getElementById("room-timer-message");
        const timerElem = document.getElementById("room-countdown");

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
                // More than 10 minutes remaining: calculate time until 10-minute mark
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