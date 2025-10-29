/**
 * Workflow Execution API Service
 * Provides methods to interact with the workflow execution engine
 */

import { api } from './api';

export interface WorkflowExecutionRequest {
  workflow_id: number;
  input_data?: Record<string, any>;
  verbose?: boolean;
}

export interface WorkflowExecutionResponse {
  status: string;
  message: string;
  execution_id: string;
  workflow_name: string;
  execution_status: string;
}

export interface ExecutionStatus {
  execution_id: string;
  workflow_id: number;
  workflow_name: string;
  user_id: number;
  username: string;
  status: 'pending' | 'running' | 'completed' | 'failed' | 'cancelled';
  start_time: string;
  end_time?: string;
  input_data?: Record<string, any>;
  verbose: boolean;
  progress: number;
  current_node?: string;
  results?: Record<string, any>;
  errors?: Record<string, any>;
}

export interface ExecutionLog {
  timestamp: string;
  level: string;
  message: string;
  service_type?: string;
  execution_id?: string;
}

export interface WorkflowDashboard {
  workflows: {
    total: number;
    active: number;
    inactive: number;
  };
  recent_activity: {
    total_executions: number;
    successful_executions: number;
    failed_executions: number;
    active_executions: number;
  };
  recent_logs: ExecutionLog[];
  last_updated: string;
}

export interface ServiceStatus {
  status: 'available' | 'unavailable';
  name: string;
  description: string;
  error?: string;
}

export interface SystemHealth {
  system_health: {
    database: string;
    api: string;
    workflow_engine: string;
  };
  statistics: {
    total_workflows: number;
    total_users: number;
    recent_activity: any;
  };
  last_updated: string;
}

export class WorkflowExecutionApi {
  /**
   * Execute a workflow
   */
  static async executeWorkflow(request: WorkflowExecutionRequest): Promise<WorkflowExecutionResponse> {
    const response = await api.post('/workflow-execution/execute', request);
    return response.data;
  }

  /**
   * Get execution status
   */
  static async getExecutionStatus(executionId: string): Promise<ExecutionStatus> {
    const response = await api.get(`/workflow-execution/status/${executionId}`);
    return response.data;
  }

  /**
   * Get all active executions for current user
   */
  static async getActiveExecutions(): Promise<{ executions: ExecutionStatus[]; total_count: number }> {
    const response = await api.get('/workflow-execution/active');
    return response.data;
  }

  /**
   * Cancel an execution
   */
  static async cancelExecution(executionId: string): Promise<{ status: string; message: string; execution_id: string }> {
    const response = await api.delete(`/workflow-execution/cancel/${executionId}`);
    return response.data;
  }

  /**
   * Get execution logs
   */
  static async getExecutionLogs(executionId: string, limit: number = 100): Promise<{ execution_id: string; logs: ExecutionLog[]; total_count: number }> {
    const response = await api.get(`/workflow-execution/logs/${executionId}?limit=${limit}`);
    return response.data;
  }

  /**
   * Get workflow execution history
   */
  static async getWorkflowExecutionHistory(
    workflowId: number,
    limit: number = 50,
    offset: number = 0,
    statusFilter?: string
  ): Promise<{
    status: string;
    workflow_id: number;
    workflow_name: string;
    executions: ExecutionStatus[];
    pagination: {
      total_count: number;
      limit: number;
      offset: number;
      has_more: boolean;
    };
  }> {
    let url = `/workflow-execution/workflow/${workflowId}/history?limit=${limit}&offset=${offset}`;
    if (statusFilter) {
      url += `&status_filter=${statusFilter}`;
    }
    const response = await api.get(url);
    return response.data;
  }

  /**
   * Get workflow dashboard
   */
  static async getWorkflowDashboard(): Promise<{ status: string; dashboard: WorkflowDashboard }> {
    const response = await api.get('/workflow-monitoring/dashboard');
    return response.data;
  }

  /**
   * Get workflow status
   */
  static async getWorkflowStatus(workflowId: number): Promise<{
    status: string;
    workflow: any;
    nodes: any[];
    statistics: any;
    recent_logs: ExecutionLog[];
  }> {
    const response = await api.get(`/workflow-monitoring/workflow/${workflowId}/status`);
    return response.data;
  }

  /**
   * Get workflow executions with filtering and pagination
   */
  static async getWorkflowExecutions(
    workflowId: number,
    limit: number = 20,
    offset: number = 0,
    statusFilter?: string
  ): Promise<{
    status: string;
    workflow_id: number;
    workflow_name: string;
    executions: ExecutionStatus[];
    pagination: {
      total_count: number;
      limit: number;
      offset: number;
      has_more: boolean;
    };
  }> {
    let url = `/workflow-monitoring/workflow/${workflowId}/executions?limit=${limit}&offset=${offset}`;
    if (statusFilter) {
      url += `&status_filter=${statusFilter}`;
    }
    const response = await api.get(url);
    return response.data;
  }

  /**
   * Get service status
   */
  static async getServiceStatus(): Promise<{
    status: string;
    services: Record<string, ServiceStatus>;
    total_services: number;
    available_services: number;
    last_updated: string;
  }> {
    const response = await api.get('/workflow-monitoring/service-status');
    return response.data;
  }

  /**
   * Get system health
   */
  static async getSystemHealth(): Promise<{ status: string } & SystemHealth> {
    const response = await api.get('/workflow-monitoring/system-health');
    return response.data;
  }

  /**
   * Poll execution status (for real-time updates)
   */
  static async pollExecutionStatus(
    executionId: string,
    interval: number = 2000,
    maxAttempts: number = 150 // 5 minutes max
  ): Promise<ExecutionStatus> {
    return new Promise((resolve, reject) => {
      let attempts = 0;
      
      const poll = async () => {
        try {
          attempts++;
          const status = await this.getExecutionStatus(executionId);
          
          // If execution is complete or failed, resolve
          if (['completed', 'failed', 'cancelled'].includes(status.status)) {
            resolve(status);
            return;
          }
          
          // If max attempts reached, resolve with current status
          if (attempts >= maxAttempts) {
            resolve(status);
            return;
          }
          
          // Continue polling
          setTimeout(poll, interval);
          
        } catch (error) {
          reject(error);
        }
      };
      
      poll();
    });
  }
}

export default WorkflowExecutionApi;
