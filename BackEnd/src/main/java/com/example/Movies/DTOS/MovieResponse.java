package com.example.Movies.DTOS;

import lombok.AllArgsConstructor;
import lombok.Getter;
import lombok.NoArgsConstructor;
import lombok.Setter;

import java.util.List;
@Setter
@Getter
@AllArgsConstructor
@NoArgsConstructor
public class MovieResponse {

    private Long movie_id;
    private String title;
    private List<String> genres;
    private String overview;
    private String release_date;
    private Double popularity;
}
