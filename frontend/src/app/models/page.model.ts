/** One page of results; mirrors backend dto/PageResponse.java (ADR-020). */
export interface PageResponse<T> {
  items: T[];
  page: number;
  size: number;
  totalItems: number;
  totalPages: number;
}
