import { User, Product } from './types';

export interface ValidationResult {
    isValid: boolean;
    error?: string;
}

export function validateEmail(email: string): boolean {
    const re = /^[^@]+@[^@]+\.[^@]+$/;
    return re.test(email);
}

export function validatePassword(password: string): ValidationResult {
    if (password.length < 8) {
        return { isValid: false, error: "Password must be at least 8 characters" };
    }
    return { isValid: true };
}

export class InputValidator {
    validate(data: any): ValidationResult {
        if (!data) return { isValid: false, error: "Data is empty" };
        return { isValid: true };
    }

    sanitize(input: string): string {
        return input.replace(/</g, "&lt;").replace(/>/g, "&gt;");
    }
}
