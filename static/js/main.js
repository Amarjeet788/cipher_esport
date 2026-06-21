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
                // Read title and game text content
                const title = card.querySelector('h3').textContent.toLowerCase();
                const gameInfo = card.querySelector('.card-body').textContent.toLowerCase();

                if (title.includes(searchTerm) || gameInfo.includes(searchTerm)) {
                    card.style.display = 'flex'; // Matches original grid styling layout
                } else {
                    card.style.display = 'none';
                }
            });
        });
    }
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
        // Taking the top 3 tournaments for the featured preview section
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