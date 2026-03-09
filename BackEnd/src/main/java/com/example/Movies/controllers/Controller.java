package com.example.Movies.controllers;

import com.example.Movies.DTOS.MovieDTO;
import com.example.Movies.DTOS.RecommendationResponse;
import com.example.Movies.service.RecommendationService;
import org.springframework.beans.factory.annotation.Autowired;
import org.springframework.web.bind.annotation.CrossOrigin;
import org.springframework.web.bind.annotation.GetMapping;
import org.springframework.web.bind.annotation.PostMapping;
import org.springframework.web.bind.annotation.RequestBody;
import org.springframework.web.bind.annotation.RequestMapping;
import org.springframework.web.bind.annotation.RequestMethod;
import org.springframework.web.bind.annotation.RestController;

@RestController
public class Controller {
    @Autowired
    private RecommendationService recommendationService;
    
    @RequestMapping(value = "/api/recommend", method = RequestMethod.POST)
    public RecommendationResponse recommend(@RequestBody MovieDTO request) {
        System.out.println("Received request: " + request);
        System.out.println("Genres: " + request.getGenres());
        return recommendationService.getRecommendations(request);
    }
    

}
