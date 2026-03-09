package com.example.Movies.controllers;

import com.example.Movies.DTOS.MovieDTO;
import com.example.Movies.DTOS.MovieResponse;
import com.example.Movies.DTOS.RecommendationResponse;
import com.example.Movies.Repos.WatchLaterMovieRepo;
import com.example.Movies.entity.WatchLaterMovies;
import org.springframework.beans.factory.annotation.Autowired;
import org.springframework.web.bind.annotation.*;

import java.time.LocalDateTime;
import java.util.ArrayList;
import java.util.List;
import java.util.TimeZone;

@RestController
public class WatchLater {
    @Autowired
    WatchLaterMovieRepo watchLaterMovieRepo;
    @PostMapping("/api/watch-later")
    public WatchLaterMovies SaveToWatchLater(@RequestBody MovieResponse movieResponse)

    {
        WatchLaterMovies  watchLaterMovies=new WatchLaterMovies();
        watchLaterMovies.setOverview(movieResponse.getOverview());
        watchLaterMovies.setTitle(movieResponse.getTitle());
        watchLaterMovies.setReleaseDate(movieResponse.getRelease_date());
        watchLaterMovies.setMovieId(movieResponse.getMovie_id());
        watchLaterMovies.setSaveTime(LocalDateTime.now());
        return watchLaterMovieRepo.save(watchLaterMovies);
    }
    @GetMapping("/api/watch-later")
    public List<WatchLaterMovies> getWatchLater()
    {
         return watchLaterMovieRepo.findAll();
    }
}
