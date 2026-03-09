package com.example.Movies.Repos;

import com.example.Movies.entity.WatchLaterMovies;
import org.springframework.data.jpa.repository.JpaRepository;

public interface WatchLaterMovieRepo extends JpaRepository<WatchLaterMovies,Long> {

}
