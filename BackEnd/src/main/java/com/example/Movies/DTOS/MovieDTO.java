// src/main/java/com/example/Movies/DTOS/MovieDTO.java
package com.example.Movies.DTOS;

import com.fasterxml.jackson.annotation.JsonProperty;
import lombok.*;

import java.util.List;

@Getter
@Setter
@NoArgsConstructor
@AllArgsConstructor
public class MovieDTO {
    public List<String> getGenres() {
        return genres;
    }

    private List<String> genres;

    @JsonProperty("year_min")
    private Integer yearMin;

    @JsonProperty("year_max")
    private Integer yearMax;

    private Integer page;

    @JsonProperty("page_size")
    private Integer pageSize;
}