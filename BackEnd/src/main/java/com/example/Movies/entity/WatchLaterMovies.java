package com.example.Movies.entity;

import jakarta.persistence.*;
import lombok.*;

import java.time.LocalDateTime;

@Setter
@Getter
@AllArgsConstructor
@NoArgsConstructor
@ToString
@Entity
@Table(name = "WatchLaterMovies")
public class WatchLaterMovies {

    @Id
    @GeneratedValue(strategy = GenerationType.IDENTITY)
    Long id;
    @Column(name = "movie_id")
    Long movieId;
    @Column(name = "title")
    String title;

    @Column(name = "overview")
    String overview;
    @Column(name = "releaseDate")
    String releaseDate;
    @Column(name = "savedAt")
    LocalDateTime saveTime;

}
