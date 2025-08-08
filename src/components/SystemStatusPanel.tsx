/**
 * System Status Panel Component
 * Displays fog node status and operational metrics
 */

import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import { Badge } from "@/components/ui/badge";
import { Progress } from "@/components/ui/progress";
import { cn } from "@/lib/utils";
import { 
  Server, 
  Database, 
  Cloud, 
  Activity, 
  AlertTriangle,
  CheckCircle,
  XCircle
} from "lucide-react";
import { SystemStatus } from "@/lib/api";

interface SystemStatusPanelProps {
  status: SystemStatus | null;
  isLoading: boolean;
  isConnected: boolean;
  className?: string;
}

export function SystemStatusPanel({ 
  status, 
  isLoading, 
  isConnected, 
  className 
}: SystemStatusPanelProps) {
  const getStatusColor = (status: string) => {
    switch (status?.toLowerCase()) {
      case 'healthy':
      case 'operational':
      case 'active':
      case 'connected':
        return 'text-fog-active';
      case 'unhealthy':
      case 'error':
      case 'failed':
      case 'disconnected':
        return 'text-fog-error';
      default:
        return 'text-fog-inactive';
    }
  };

  const getStatusIcon = (status: string) => {
    switch (status?.toLowerCase()) {
      case 'healthy':
      case 'operational':
      case 'active':
      case 'connected':
        return CheckCircle;
      case 'unhealthy':
      case 'error':
      case 'failed':
      case 'disconnected':
        return XCircle;
      default:
        return AlertTriangle;
    }
  };

  if (isLoading) {
    return (
      <Card className={cn("animate-pulse", className)}>
        <CardHeader>
          <CardTitle className="flex items-center space-x-2">
            <Server className="h-5 w-5" />
            <span>System Status</span>
          </CardTitle>
        </CardHeader>
        <CardContent>
          <div className="space-y-4">
            <div className="h-4 bg-muted rounded"></div>
            <div className="h-4 bg-muted rounded w-3/4"></div>
            <div className="h-4 bg-muted rounded w-1/2"></div>
          </div>
        </CardContent>
      </Card>
    );
  }

  if (!isConnected || !status) {
    return (
      <Card className={cn("border-fog-error/20 bg-fog-error/5", className)}>
        <CardHeader>
          <CardTitle className="flex items-center space-x-2 text-fog-error">
            <XCircle className="h-5 w-5" />
            <span>System Status</span>
          </CardTitle>
        </CardHeader>
        <CardContent>
          <div className="space-y-2">
            <Badge variant="outline" className="text-fog-error border-fog-error/20">
              Disconnected
            </Badge>
            <p className="text-sm text-muted-foreground">
              Unable to connect to fog node. Please check the backend service.
            </p>
          </div>
        </CardContent>
      </Card>
    );
  }

  const StatusIcon = getStatusIcon(status.status);

  return (
    <Card className={cn(
      "transition-all duration-300",
      status.status === 'healthy' ? 'border-fog-active/20 bg-fog-active/5' : 'border-fog-error/20 bg-fog-error/5',
      className
    )}>
      <CardHeader>
        <CardTitle className="flex items-center justify-between">
          <div className="flex items-center space-x-2">
            <Server className="h-5 w-5" />
            <span>Fog Node Status</span>
          </div>
          <Badge 
            variant="outline" 
            className={cn(
              getStatusColor(status.status),
              status.status === 'healthy' ? 'border-fog-active/20' : 'border-fog-error/20'
            )}
          >
            <StatusIcon className="h-3 w-3 mr-1" />
            {status.status}
          </Badge>
        </CardTitle>
      </CardHeader>
      
      <CardContent className="space-y-6">
        {/* System Information */}
        <div className="space-y-2">
          <h4 className="text-sm font-medium">System Information</h4>
          <div className="grid grid-cols-2 gap-2 text-sm">
            <div>
              <span className="text-muted-foreground">Node ID:</span>
              <span className="ml-2 font-mono">{status.fog_node_id}</span>
            </div>
            <div>
              <span className="text-muted-foreground">Version:</span>
              <span className="ml-2">{status.system_info.version}</span>
            </div>
          </div>
        </div>

        {/* Database Status */}
        <div className="space-y-3">
          <div className="flex items-center space-x-2">
            <Database className="h-4 w-4" />
            <h4 className="text-sm font-medium">Database</h4>
            <Badge 
              variant="outline" 
              className={cn(
                status.database.connected ? 'text-fog-active border-fog-active/20' : 'text-fog-error border-fog-error/20'
              )}
            >
              {status.database.connected ? 'Connected' : 'Disconnected'}
            </Badge>
          </div>
          
          <div className="grid grid-cols-2 gap-4 text-sm">
            <div>
              <span className="text-muted-foreground">Total Records:</span>
              <span className="ml-2 font-bold">{status.database.total_records.toLocaleString()}</span>
            </div>
            <div>
              <span className="text-muted-foreground">Active Devices:</span>
              <span className="ml-2 font-bold">{status.database.total_devices}</span>
            </div>
          </div>

          <div className="space-y-2">
            <div className="flex justify-between text-sm">
              <span className="text-muted-foreground">Cloud Forwarding Rate</span>
              <span className="font-medium">{status.database.forwarding_rate_percent}%</span>
            </div>
            <Progress 
              value={status.database.forwarding_rate_percent} 
              className="h-2"
            />
          </div>
        </div>

        {/* Recent Activity */}
        <div className="space-y-3">
          <div className="flex items-center space-x-2">
            <Activity className="h-4 w-4" />
            <h4 className="text-sm font-medium">24h Activity</h4>
          </div>
          
          <div className="grid grid-cols-2 gap-4 text-sm">
            <div>
              <span className="text-muted-foreground">New Records:</span>
              <span className="ml-2 font-bold text-primary">{status.recent_activity_24h.new_records}</span>
            </div>
            <div>
              <span className="text-muted-foreground">Anomalies:</span>
              <span className={cn(
                "ml-2 font-bold",
                status.recent_activity_24h.anomalies_detected > 0 ? 'text-health-warning' : 'text-fog-active'
              )}>
                {status.recent_activity_24h.anomalies_detected}
              </span>
            </div>
            <div>
              <span className="text-muted-foreground">Avg Quality:</span>
              <span className="ml-2 font-bold">{(status.recent_activity_24h.average_data_quality * 100).toFixed(1)}%</span>
            </div>
            <div>
              <span className="text-muted-foreground">Forwarded:</span>
              <span className="ml-2 font-bold">{status.recent_activity_24h.forwarded_to_cloud}</span>
            </div>
          </div>
        </div>

        {/* Fog Capabilities */}
        <div className="space-y-3">
          <div className="flex items-center space-x-2">
            <Cloud className="h-4 w-4" />
            <h4 className="text-sm font-medium">Fog Capabilities</h4>
          </div>
          
          <div className="grid grid-cols-2 gap-2">
            {Object.entries(status.fog_capabilities).map(([key, value]) => (
              <div key={key} className="flex items-center justify-between text-xs">
                <span className="text-muted-foreground capitalize">
                  {key.replace(/_/g, ' ')}:
                </span>
                <Badge 
                  variant="outline" 
                  className={cn(
                    "text-xs",
                    value === 'active' ? 'text-fog-active border-fog-active/20' : 'text-fog-inactive border-fog-inactive/20'
                  )}
                >
                  {value}
                </Badge>
              </div>
            ))}
          </div>
        </div>

        {/* Performance Metrics */}
        <div className="space-y-2 pt-2 border-t">
          <h4 className="text-sm font-medium">Performance</h4>
          <div className="grid grid-cols-3 gap-2 text-xs">
            <div className="text-center">
              <div className="text-muted-foreground">Latency</div>
              <div className="font-medium">{status.performance_metrics.processing_latency}</div>
            </div>
            <div className="text-center">
              <div className="text-muted-foreground">Storage</div>
              <div className="font-medium">{status.performance_metrics.storage_utilization}</div>
            </div>
            <div className="text-center">
              <div className="text-muted-foreground">API</div>
              <div className="font-medium">{status.performance_metrics.api_responsiveness}</div>
            </div>
          </div>
        </div>
      </CardContent>
    </Card>
  );
}