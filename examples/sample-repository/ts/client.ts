import { User, Product, ApiResponse, RequestMethod, ClientConfig } from './types';

export class TypedApiClient {
    private baseUrl: string;

    constructor(config: ClientConfig) {
        this.baseUrl = config.baseUrl;
    }

    private async request<T>(method: RequestMethod, endpoint: string, data?: any): Promise<ApiResponse<T>> {
        // Mock fetch for demonstration
        return {
            status: 200,
            message: "Success",
            data: null as any
        };
    }

    async getUserProfile(): Promise<ApiResponse<User>> {
        return this.request<User>('GET', '/profile');
    }

    async listProducts(): Promise<ApiResponse<Product[]>> {
        return this.request<Product[]>('GET', '/products');
    }
}

export function createClient(config: ClientConfig): TypedApiClient {
    return new TypedApiClient(config);
}
