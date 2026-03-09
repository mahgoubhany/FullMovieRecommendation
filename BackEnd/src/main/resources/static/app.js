// Use relative URL since frontend is served from same origin
const API_BASE_URL = 'http://127.0.0.1:8080/api';

// Tab switching
document.querySelectorAll('.tab-btn').forEach(btn => {
    btn.addEventListener('click', () => {
        const tabName = btn.dataset.tab;
        
        // Update active tab button
        document.querySelectorAll('.tab-btn').forEach(b => b.classList.remove('active'));
        btn.classList.add('active');
        
        // Update active tab content
        document.querySelectorAll('.tab-content').forEach(content => content.classList.remove('active'));
        document.getElementById(`${tabName}-tab`).classList.add('active');
        
        // Load watch later list when switching to that tab
        if (tabName === 'watch-later') {
            loadWatchLater();
        }
    });
});

// Recommendation form submission
document.getElementById('recommendation-form').addEventListener('submit', async (e) => {
    e.preventDefault();
    
    const formData = new FormData(e.target);
    const selectedGenres = Array.from(document.querySelectorAll('input[name="genres"]:checked'))
        .map(cb => cb.value);
    
    const requestData = {
        genres: selectedGenres,
        year_min: formData.get('year_min') ? parseInt(formData.get('year_min')) : null,
        year_max: formData.get('year_max') ? parseInt(formData.get('year_max')) : null,
        page: formData.get('page') ? parseInt(formData.get('page')) : 1,
        page_size: formData.get('page_size') ? parseInt(formData.get('page_size')) : 20
    };
    
    // Remove null values
    Object.keys(requestData).forEach(key => {
        if (requestData[key] === null || requestData[key] === '') {
            delete requestData[key];
        }
    });
    
    await getRecommendations(requestData);
});

// Get recommendations
async function getRecommendations(requestData) {
    const loadingEl = document.getElementById('loading');
    const resultsSection = document.getElementById('results-section');
    const resultsEl = document.getElementById('results');
    
    loadingEl.classList.remove('hidden');
    resultsSection.classList.add('hidden');
    resultsEl.innerHTML = '';
    
    try {
        const response = await fetch(`${API_BASE_URL}/recommend`, {
            method: 'POST',
            headers: {
                'Content-Type': 'application/json',
            },
            body: JSON.stringify(requestData)
        });
        
        if (!response.ok) {
            const errorText = await response.text();
            throw new Error(`HTTP error! status: ${response.status}, message: ${errorText}`);
        }
        
        const data = await response.json();
        
        loadingEl.classList.add('hidden');
        resultsSection.classList.remove('hidden');
        
        // Display total count
        document.getElementById('total-count').textContent = 
            `Found ${data.total_count || 0} movies`;
        
        // Display movies
        if (data.recommendations && data.recommendations.length > 0) {
            displayMovies(data.recommendations, resultsEl);
            
            // Display pagination if needed
            if (data.total_count > (requestData.page_size || 20)) {
                displayPagination(requestData.page || 1, requestData.page_size || 20, data.total_count);
            } else {
                document.getElementById('pagination').innerHTML = '';
            }
        } else {
            resultsEl.innerHTML = '<p class="empty-state">No recommendations found. Try different criteria.</p>';
            document.getElementById('pagination').innerHTML = '';
        }
    } catch (error) {
        loadingEl.classList.add('hidden');
        const errorMsg = error.message.includes('Failed to fetch') 
            ? 'Cannot connect to server. Make sure the Spring Boot server is running on port 8080.'
            : 'Error loading recommendations: ' + error.message;
        showMessage(errorMsg, 'error');
        console.error('Error:', error);
    }
}

// Display movies in grid
function displayMovies(movies, container) {
    container.innerHTML = '';
    
    movies.forEach(movie => {
        const movieCard = createMovieCard(movie);
        container.appendChild(movieCard);
    });
}

// Create movie card element
function createMovieCard(movie) {
    const card = document.createElement('div');
    card.className = 'movie-card';
    
    // Store the full movie object as a data attribute (Unicode-safe base64 encoding)
    const movieJson = JSON.stringify(movie);
    const movieData = btoa(unescape(encodeURIComponent(movieJson)));
    card.setAttribute('data-movie', movieData);
    
    const genres = movie.genres && movie.genres.length > 0 
        ? movie.genres.map(g => `<span class="genre-tag">${g}</span>`).join('')
        : '<span class="genre-tag">Unknown</span>';
    
    const overview = movie.overview || 'No overview available.';
    const releaseDate = movie.release_date || 'Unknown';
    const popularity = movie.popularity ? movie.popularity.toFixed(1) : 'N/A';
    
    card.innerHTML = `
        <div class="movie-card-header">
            <h3>${movie.title || 'Untitled'}</h3>
        </div>
        <div class="movie-card-body">
            <div class="movie-genres">${genres}</div>
            <p class="movie-overview">${overview}</p>
            <div class="movie-details">
                <span>📅 ${releaseDate}</span>
                <span>⭐ ${popularity}</span>
            </div>
            <div class="movie-actions">
                <button class="btn-watch-later" onclick="saveToWatchLater(this)">
                    ➕ Add to Watch Later
                </button>
            </div>
        </div>
    `;
    
    return card;
}

// Save movie to watch later
async function saveToWatchLater(button) {
    try {
        // Get the movie card and extract movie data
        const card = button.closest('.movie-card');
        const movieData = card.getAttribute('data-movie');
        const movieJson = decodeURIComponent(escape(atob(movieData)));
        const movie = JSON.parse(movieJson);
        
        // Prepare the movie data in the format expected by the backend
        const moviePayload = {
            movie_id: movie.movie_id || null,
            title: movie.title || null,
            genres: movie.genres || [],
            overview: movie.overview || null,
            release_date: movie.release_date || null,
            popularity: movie.popularity || null
        };
        
        const response = await fetch(`${API_BASE_URL}/watch-later`, {
            method: 'POST',
            headers: {
                'Content-Type': 'application/json',
            },
            body: JSON.stringify(moviePayload)
        });
        
        if (!response.ok) {
            const errorText = await response.text();
            throw new Error(`HTTP error! status: ${response.status}, message: ${errorText}`);
        }
        
        showMessage('Movie added to watch later!', 'success');
    } catch (error) {
        const errorMsg = error.message.includes('Failed to fetch') 
            ? 'Cannot connect to server. Make sure the Spring Boot server is running on port 8080.'
            : 'Error adding to watch later: ' + error.message;
        showMessage(errorMsg, 'error');
        console.error('Error:', error);
    }
}

// Load watch later list
async function loadWatchLater() {
    const loadingEl = document.getElementById('watch-later-loading');
    const resultsEl = document.getElementById('watch-later-results');
    const emptyState = document.getElementById('watch-later-empty');
    
    loadingEl.classList.remove('hidden');
    resultsEl.innerHTML = '';
    emptyState.classList.add('hidden');
    
    try {
        const response = await fetch(`${API_BASE_URL}/watch-later`);
        
        if (!response.ok) {
            throw new Error(`HTTP error! status: ${response.status}`);
        }
        
        const movies = await response.json();
        
        loadingEl.classList.add('hidden');
        
        if (movies && movies.length > 0) {
            displayWatchLaterMovies(movies, resultsEl);
            emptyState.classList.add('hidden');
        } else {
            emptyState.classList.remove('hidden');
        }
    } catch (error) {
        loadingEl.classList.add('hidden');
        const errorMsg = error.message.includes('Failed to fetch') 
            ? 'Cannot connect to server. Make sure the Spring Boot server is running on port 8080.'
            : 'Error loading watch later list: ' + error.message;
        showMessage(errorMsg, 'error');
        console.error('Error:', error);
    }
}

// Display watch later movies
function displayWatchLaterMovies(movies, container) {
    container.innerHTML = '';
    
    movies.forEach(movie => {
        const card = document.createElement('div');
        card.className = 'movie-card';
        
        const releaseDate = movie.releaseDate || movie.release_date || 'Unknown';
        const saveTime = movie.saveTime ? new Date(movie.saveTime).toLocaleDateString() : '';
        
        card.innerHTML = `
            <div class="movie-card-header">
                <h3>${movie.title || 'Untitled'}</h3>
            </div>
            <div class="movie-card-body">
                <p class="movie-overview">${movie.overview || 'No overview available.'}</p>
                <div class="movie-details">
                    <span>📅 ${releaseDate}</span>
                    ${saveTime ? `<span>💾 Saved: ${saveTime}</span>` : ''}
                </div>
            </div>
        `;
        
        container.appendChild(card);
    });
}

// Refresh watch later button
document.getElementById('refresh-watch-later').addEventListener('click', () => {
    loadWatchLater();
});

// Display pagination
function displayPagination(currentPage, pageSize, totalCount) {
    const totalPages = Math.ceil(totalCount / pageSize);
    const paginationEl = document.getElementById('pagination');
    
    if (totalPages <= 1) {
        paginationEl.innerHTML = '';
        return;
    }
    
    let html = '';
    
    // Previous button
    html += `<button onclick="changePage(${currentPage - 1})" ${currentPage === 1 ? 'disabled' : ''}>Previous</button>`;
    
    // Page numbers
    const maxPagesToShow = 5;
    let startPage = Math.max(1, currentPage - Math.floor(maxPagesToShow / 2));
    let endPage = Math.min(totalPages, startPage + maxPagesToShow - 1);
    
    if (endPage - startPage < maxPagesToShow - 1) {
        startPage = Math.max(1, endPage - maxPagesToShow + 1);
    }
    
    if (startPage > 1) {
        html += `<button onclick="changePage(1)">1</button>`;
        if (startPage > 2) {
            html += `<span>...</span>`;
        }
    }
    
    for (let i = startPage; i <= endPage; i++) {
        html += `<button onclick="changePage(${i})" ${i === currentPage ? 'style="background: #667eea; color: white;"' : ''}>${i}</button>`;
    }
    
    if (endPage < totalPages) {
        if (endPage < totalPages - 1) {
            html += `<span>...</span>`;
        }
        html += `<button onclick="changePage(${totalPages})">${totalPages}</button>`;
    }
    
    // Next button
    html += `<button onclick="changePage(${currentPage + 1})" ${currentPage === totalPages ? 'disabled' : ''}>Next</button>`;
    
    paginationEl.innerHTML = html;
}

// Change page
function changePage(page) {
    const form = document.getElementById('recommendation-form');
    const pageInput = document.getElementById('page');
    pageInput.value = page;
    form.dispatchEvent(new Event('submit'));
    window.scrollTo({ top: 0, behavior: 'smooth' });
}

// Show success/error message
function showMessage(message, type) {
    const messageEl = document.createElement('div');
    messageEl.className = type === 'success' ? 'success-message' : 'error-message';
    messageEl.textContent = message;
    
    document.body.appendChild(messageEl);
    
    setTimeout(() => {
        messageEl.remove();
    }, 3000);
}

// Make saveToWatchLater available globally
window.saveToWatchLater = saveToWatchLater;
window.changePage = changePage;

