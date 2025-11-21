// Cypress custom commands
// You can add custom commands here that can be used across all tests

/// <reference types="cypress" />

declare global {
  namespace Cypress {
    interface Chainable {
      /**
       * Login as an admin user
       * @example cy.loginAsAdmin()
       */
      loginAsAdmin(): Chainable<void>;
      
      /**
       * Login as a learner user
       * @example cy.loginAsLearner()
       */
      loginAsLearner(): Chainable<void>;
    }
  }
}

Cypress.Commands.add('loginAsAdmin', () => {
  cy.clearLocalStorage();
  cy.visit('/login');
  cy.get('input[type="text"]').type('admin1');
  cy.get('input[type="password"]').type('admin1');
  cy.get('button[type="submit"]').click();
  // Wait for redirect
  cy.url().should('include', '/admin/banks');
});

Cypress.Commands.add('loginAsLearner', () => {
  cy.clearLocalStorage();
  cy.visit('/login');
  cy.get('input[type="text"]').type('learner1');
  cy.get('input[type="password"]').type('learner1');
  cy.get('button[type="submit"]').click();
  // Wait for redirect
  cy.url().should('include', '/runner/p1');
});

// Export empty object to make this a module
export {};

