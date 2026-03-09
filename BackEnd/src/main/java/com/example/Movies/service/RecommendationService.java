// src/main/java/com/example/Movies/service/RecommendationService.java
package com.example.Movies.service;

import com.example.Movies.DTOS.MovieDTO;
import com.example.Movies.DTOS.RecommendationResponse;
import org.springframework.stereotype.Service;
import org.springframework.web.client.RestTemplate;

@Service
public class RecommendationService {

    private static final String URL = "http://127.0.0.1:8000/recommend";

    public RecommendationResponse getRecommendations(MovieDTO request) {
        RestTemplate restTemplate = new RestTemplate();
        return restTemplate.postForObject(URL, request, RecommendationResponse.class);
    }
}