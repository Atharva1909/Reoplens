export interface User {
    id: string;
    username: string;
    email: string;
    createdAt: Date;
}

export interface Product {
    id: string;
    name: string;
    description: string;
    price: number;
    createdBy: string;
}

export interface ApiResponse<T> {
    data: T | null;
    status: number;
    message: string;
}

export interface AuthToken {
    token: string;
    expiresAt: number;
    userId: string;
}

export type RequestMethod = 'GET' | 'POST' | 'PUT' | 'DELETE';

export interface ClientConfig {
    baseUrl: string;
    timeout?: number;
}
