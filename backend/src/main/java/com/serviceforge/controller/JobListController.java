package com.serviceforge.controller;

import com.serviceforge.dto.JobPage;
import com.serviceforge.service.JobListService;
import org.springframework.http.ResponseEntity;
import org.springframework.util.MultiValueMap;
import org.springframework.web.bind.annotation.GetMapping;
import org.springframework.web.bind.annotation.RequestMapping;
import org.springframework.web.bind.annotation.RequestParam;
import org.springframework.web.bind.annotation.RestController;

/**
 * Feature 5, GET /api/jobs (ADR-018, ADR-019). Takes the raw query map so JobListParameters can
 * apply the strict rules. Errors are raised as exceptions and mapped by the global handler
 * (ADR-004); nothing is mapped or built here.
 */
@RestController
@RequestMapping("/api/jobs")
public class JobListController {

    private final JobListService jobListService;

    public JobListController(JobListService jobListService) {
        this.jobListService = jobListService;
    }

    @GetMapping
    public ResponseEntity<JobPage> list(@RequestParam MultiValueMap<String, String> query) {
        JobListParameters p = JobListParameters.from(query);
        return ResponseEntity.ok(jobListService.list(p.getStatus(), p.getTechnicianId(),
                p.getSortBy(), p.getSortDir(), p.getPage(), p.getSize()));
    }
}