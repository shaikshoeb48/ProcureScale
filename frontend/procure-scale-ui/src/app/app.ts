import { Component, computed, inject, signal } from '@angular/core';
import { HttpClient } from '@angular/common/http';
import { toObservable, toSignal } from '@angular/core/rxjs-interop';
import { switchMap } from 'rxjs';
import { CurrencyPipe, DatePipe } from '@angular/common';

export interface PurchaseRequisition {
  id: number;
  requisition_number: string;
  title: string;
  description: string;
  department: string;
  amount: string;
  status: 'PENDING' | 'APPROVED' | 'REJECTED';
  created_at: string;
  updated_at: string;
}

/** DRF PageNumberPagination envelope */
export interface Page<T> {
  count: number;
  next: string | null;
  previous: string | null;
  results: T[];
}

const PAGE_SIZE = 20; // must match REST_FRAMEWORK['PAGE_SIZE'] in Django settings

@Component({
  selector: 'app-root',
  imports: [CurrencyPipe, DatePipe],
  templateUrl: './app.html',
  styleUrl: './app.scss'
})
export class App {
  private readonly http = inject(HttpClient);

  protected readonly page = signal(1);

  // Relative URL: the dev-server proxy forwards /api → http://localhost:8000
  // page changes → new request; switchMap cancels the previous one if still in flight
  private readonly response = toSignal(
    toObservable(this.page).pipe(
      switchMap(page =>
        this.http.get<Page<PurchaseRequisition>>('/api/purchase-requisitions/', { params: { page } })
      )
    )
  );

  protected readonly prs = computed(() => this.response()?.results ?? []);
  protected readonly total = computed(() => this.response()?.count ?? 0);
  protected readonly totalPages = computed(() => Math.max(1, Math.ceil(this.total() / PAGE_SIZE)));
  protected readonly hasPrev = computed(() => !!this.response()?.previous);
  protected readonly hasNext = computed(() => !!this.response()?.next);

  protected prevPage() { if (this.hasPrev()) this.page.update(p => p - 1); }
  protected nextPage() { if (this.hasNext()) this.page.update(p => p + 1); }
}
