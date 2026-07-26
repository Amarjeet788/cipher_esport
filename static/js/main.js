// main.js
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

    // 3 & 4. Tournament Room Countdown Timer (for tournament.html)
    initTournamentTimer();

    // 4. Match Room Countdown Timer (for match.html)
    initMatchTimer();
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
        // Limit to 3 for featured view
        tournaments.slice(0, 3).forEach(tour => {
            html += `
                <div class="card tournament-card">
                    <div class="card-header">
                        <h3>${tour.title} 🔥</h3>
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

function initTournamentTimer() {
    const tournamentContainer = document.querySelectorAll('.tournament-card');

    tournamentContainer.forEach(card => {
        const startDateStr = card.querySelector('.start_date')?.dataset.start_date;
        const hasRoomDetails = card.querySelector('[data-has-room]') ? card.querySelector('[data-has-room]').dataset.hasRoom === "true" : false;

        if (startDateStr) {
            const tournamentTime = new Date(startDateStr).getTime();
            const messageElem = card.querySelector('#room-timer-message');
            const timerElem = card.querySelector('#room-countdown');

            function updateTimer() {
                const now = new Date().getTime();
                const timeDiff = tournamentTime - now; 
                const tenMinutesInMs = 10 * 60 * 1000;

                if (timeDiff <= tenMinutesInMs) {
                    messageElem.textContent = "⚡ Room ID & Password can be live at any moment! Keep refreshing page.";
                    messageElem.style.color = "#ff4d4d";
                    timerElem.textContent = "";
                } else {
                    const timeUntilTenMin = timeDiff - tenMinutesInMs;
                    
                    const hours = Math.floor((timeUntilTenMin % (1000 * 60 * 60 * 24)) / (1000 * 60 * 60));
                    const minutes = Math.floor((timeUntilTenMin % (1000 * 60 * 60)) / (1000 * 60));
                    const seconds = Math.floor((timeUntilTenMin % (1000 * 60)) / 1000);

                    messageElem.textContent = "🔒 Room ID & Password will be revealed 10 minutes before start.";
                    timerElem.textContent = `Revealing in: ${hours}h ${minutes}m ${seconds}s`;
                }
            }

            updateTimer();
            setInterval(updateTimer, 1000);
        }
    });
}


function initMatchTimer() {
    const matchContainer = document.querySelectorAll('.match-details'); // Target the specific match page
    
    matchContainer.forEach(card => {
        const startDateStr = card.querySelector('[data-start-date]')?.dataset.start_date;
        const hasRoomDetails = card.querySelector('[data-has-room]') ? card.querySelector('[data-has-room]').dataset.hasRoom === "true" : false;

        if (startDateStr) {
            const tournamentTime = new Date(startDateStr).getTime();
            const messageElem = card.querySelector('#room-timer-message');
            const timerElem = card.querySelector('#room-countdown');

            function updateTimer() {
                const now = new Date().getTime();
                const timeDiff = tournamentTime - now; 
                const tenMinutesInMs = 10 * 60 * 1000;

                if (timeDiff <= tenMinutesInMs) {
                    messageElem.textContent = "⚡ Room ID & Password can be live at any moment! Keep refreshing page.";
                    messageElem.style.color = "#ff4d4d";
                    timerElem.textContent = "";
                } else {
                    const timeUntilTenMin = timeDiff - tenMinutesInMs;
                    
                    const hours = Math.floor((timeUntilTenMin % (1000 * 60 * 60 * 24)) / (1000 * 60 * 60));
                    const minutes = Math.floor((timeUntilTenMin % (1000 * 60 * 60)) / (1000 * 60));
                    const seconds = Math.floor((timeUntilTenMin % (1000 * 60)) / 1000);

                    messageElem.textContent = "🔒 Room ID & Password will be revealed 10 minutes before start.";
                    timerElem.textContent = `Revealing in: ${hours}h ${minutes}m ${seconds}s`;
                }
            }

            updateTimer();
            setInterval(updateTimer, 1000);
        }
    });
}
