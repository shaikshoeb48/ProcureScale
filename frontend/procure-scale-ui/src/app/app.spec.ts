import { TestBed } from '@angular/core/testing';
import { provideHttpClient } from '@angular/common/http';
import { HttpTestingController, provideHttpClientTesting } from '@angular/common/http/testing';
import { App } from './app';

describe('App', () => {
  let httpMock: HttpTestingController;

  beforeEach(async () => {
    await TestBed.configureTestingModule({
      imports: [App],
      providers: [provideHttpClient(), provideHttpClientTesting()],
    }).compileComponents();
    httpMock = TestBed.inject(HttpTestingController);
  });

  afterEach(() => httpMock.verify());

  it('should render purchase requisitions from the API', async () => {
    const fixture = TestBed.createComponent(App);
    fixture.detectChanges(); // runs the toObservable effect → fires the page=1 request

    httpMock.expectOne(r => r.url === '/api/purchase-requisitions/' && r.params.get('page') === '1').flush({
      count: 1,
      next: null,
      previous: null,
      results: [
      {
        id: 1,
        requisition_number: 'PR-00001',
        title: 'Laptop Purchase',
        description: '',
        department: 'Engineering',
        amount: '750000.00',
        status: 'PENDING',
        created_at: '2026-11-13T10:00:00Z',
        updated_at: '2026-11-13T10:00:00Z',
      },
    ]});
    await fixture.whenStable();

    const compiled = fixture.nativeElement as HTMLElement;
    expect(compiled.querySelector('h1')?.textContent).toContain('Purchase Requisitions');
    expect(compiled.querySelector('tbody')?.textContent).toContain('PR-00001');
    expect(compiled.querySelector('.pager')?.textContent).toContain('Page 1 of 1');
  });
});
