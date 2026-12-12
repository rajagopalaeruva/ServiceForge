package com.serviceforge.dto;

import com.serviceforge.model.Job;
import java.util.List;

/** One page of the job list (Feature 5, ADR-019). Immutable. */
public final class JobPage {
    private final List<Job> items;
    private final int page;
    private final int size;
    private final long totalItems;
    private final int totalPages;

    public JobPage(List<Job> items, int page, int size, long totalItems, int totalPages) {
        this.items = List.copyOf(items);
        this.page = page;
        this.size = size;
        this.totalItems = totalItems;
        this.totalPages = totalPages;
    }

    public List<Job> getItems() {
        return items;
    }

    public int getPage() {
        return page;
    }

    public int getSize() {
        return size;
    }

    public long getTotalItems() {
        return totalItems;
    }

    public int getTotalPages() {
        return totalPages;
    }
}