// Cypress tests for role-based authentication

describe('Admin Authentication Flow', () => {
  beforeEach(() => {
    // Clear localStorage before each test
    cy.clearLocalStorage();
    cy.visit('/login');
  });

  it('should login as admin and land on /admin/banks', () => {
    // Login as admin
    cy.get('input[type="text"]').type('admin1');
    cy.get('input[type="password"]').type('admin1');
    cy.get('button[type="submit"]').click();

    // Should redirect to /admin/banks
    cy.url().should('include', '/admin/banks');
    
    // Should see admin navigation
    cy.contains('Admin').should('be.visible');
    
    // Should be able to visit runner page
    cy.visit('/runner/p1');
    cy.url().should('include', '/runner/p1');
  });

  it('should allow admin to access runner page', () => {
    // Login as admin
    cy.get('input[type="text"]').type('admin1');
    cy.get('input[type="password"]').type('admin1');
    cy.get('button[type="submit"]').click();

    // Wait for redirect
    cy.url().should('include', '/admin/banks');
    
    // Navigate to runner
    cy.contains('Runner').click();
    cy.url().should('include', '/runner/p1');
  });
});

describe('Learner Authentication Flow', () => {
  beforeEach(() => {
    // Clear localStorage before each test
    cy.clearLocalStorage();
    cy.visit('/login');
  });

  it('should login as learner and land on /runner/p1', () => {
    // Login as learner
    cy.get('input[type="text"]').type('learner1');
    cy.get('input[type="password"]').type('learner1');
    cy.get('button[type="submit"]').click();

    // Should redirect to /runner/p1
    cy.url().should('include', '/runner/p1');
    
    // Should NOT see admin navigation
    cy.contains('Admin').should('not.exist');
  });

  it('should redirect learner from /admin/banks to /login with toast', () => {
    // Login as learner
    cy.get('input[type="text"]').type('learner1');
    cy.get('input[type="password"]').type('learner1');
    cy.get('button[type="submit"]').click();

    // Wait for redirect to runner
    cy.url().should('include', '/runner/p1');
    
    // Try to access admin page
    cy.visit('/admin/banks');
    
    // Should see access denied toast
    cy.contains('Access denied').should('be.visible');
    cy.contains('Admin role required').should('be.visible');
    
    // Should redirect to login
    cy.url().should('include', '/login');
  });
});

describe('Route Protection', () => {
  it('should redirect unauthenticated user to /login', () => {
    cy.clearLocalStorage();
    
    // Try to access protected route
    cy.visit('/runner/p1');
    cy.url().should('include', '/login');
    
    // Try to access admin route
    cy.visit('/admin/banks');
    cy.url().should('include', '/login');
  });
});

