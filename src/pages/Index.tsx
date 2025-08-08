/**
 * FogBus Health Monitoring Dashboard
 * Main dashboard page for the fog node health monitoring system
 */

import { useState, useEffect } from "react";
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { Separator } from "@/components/ui/separator";
import { Alert, AlertDescription } from "@/components/ui/alert";
import { useToast } from "@/hooks/use-toast";
import { cn } from "@/lib/utils";
import { 
  Activity,
  Server,
  Database,
  Cloud,
  Thermometer,
  Heart,
  Droplets,
  TrendingUp,
  Users,
  RefreshCw,
  AlertTriangle,
  CheckCircle,
  Wifi,
  WifiOff
} from "lucide-react";

// Import custom components
import { HealthMetricCard } from "@/components/HealthMetricCard";
import { SystemStatusPanel } from "@/components/SystemStatusPanel";
import { SensorDataForm } from "@/components/SensorDataForm";
import { RecentDataTable } from "@/components/RecentDataTable";

// Import API and types
import { 
  fogNodeAPI, 
  SystemStatus, 
  SensorDataResponse, 
  checkConnection,
  LatestDataResponse 
} from "@/lib/api";

const Index = () => {
  const [systemStatus, setSystemStatus] = useState<SystemStatus | null>(null);
  const [isLoading, setIsLoading] = useState(true);
  const [isConnected, setIsConnected] = useState(false);
  const [refreshTrigger, setRefreshTrigger] = useState(0);
  const [lastUpdate, setLastUpdate] = useState<Date>(new Date());
  const { toast } = useToast();

  // Auto-refresh interval (30 seconds)
  const REFRESH_INTERVAL = 30000;

  const fetchSystemStatus = async () => {
    try {
      setIsConnected(true);
      const status = await fogNodeAPI.getSystemStatus();
      setSystemStatus(status);
      setLastUpdate(new Date());
    } catch (error) {
      console.error('Error fetching system status:', error);
      setIsConnected(false);
      setSystemStatus(null);
    } finally {
      setIsLoading(false);
    }
  };

  const checkConnectionStatus = async () => {
    const connected = await checkConnection();
    setIsConnected(connected);
    if (!connected) {
      setSystemStatus(null);
    }
  };

  useEffect(() => {
    fetchSystemStatus();
    
    // Set up auto-refresh
    const interval = setInterval(() => {
      checkConnectionStatus();
      if (isConnected) {
        fetchSystemStatus();
      }
    }, REFRESH_INTERVAL);

    return () => clearInterval(interval);
  }, []);

  const handleDataSubmitted = (response: SensorDataResponse) => {
    // Refresh data table when new data is submitted
    setRefreshTrigger(prev => prev + 1);
    
    // Refresh system status after a short delay
    setTimeout(() => {
      fetchSystemStatus();
    }, 1000);
  };

  const handleManualRefresh = () => {
    fetchSystemStatus();
    setRefreshTrigger(prev => prev + 1);
    toast({
      title: "Refreshed",
      description: "Dashboard data has been updated",
    });
  };

  // Calculate overview metrics from system status
  const getOverviewMetrics = () => {
    if (!systemStatus) return null;

    return {
      totalRecords: systemStatus.database.total_records,
      activeDevices: systemStatus.database.total_devices,
      recentRecords: systemStatus.recent_activity_24h.new_records,
      anomalies: systemStatus.recent_activity_24h.anomalies_detected,
      avgQuality: systemStatus.recent_activity_24h.average_data_quality,
      forwardingRate: systemStatus.database.forwarding_rate_percent,
    };
  };

  const metrics = getOverviewMetrics();

  return (
    <div className="min-h-screen bg-gradient-dashboard">
      {/* Header */}
      <div className="bg-card border-b shadow-sm">
        <div className="container mx-auto px-4 py-6">
          <div className="flex items-center justify-between">
            <div className="space-y-1">
              <h1 className="text-3xl font-bold tracking-tight">
                FogBus Health Monitoring
              </h1>
              <p className="text-muted-foreground">
                IoT → Fog → Cloud Architecture Dashboard
              </p>
            </div>
            
            <div className="flex items-center space-x-4">
              {/* Connection Status */}
              <div className="flex items-center space-x-2">
                {isConnected ? (
                  <>
                    <Wifi className="h-4 w-4 text-fog-active" />
                    <Badge variant="outline" className="text-fog-active border-fog-active/20">
                      Connected
                    </Badge>
                  </>
                ) : (
                  <>
                    <WifiOff className="h-4 w-4 text-fog-error" />
                    <Badge variant="outline" className="text-fog-error border-fog-error/20">
                      Disconnected
                    </Badge>
                  </>
                )}
              </div>
              
              {/* Last Update */}
              <div className="text-sm text-muted-foreground">
                Last update: {lastUpdate.toLocaleTimeString()}
              </div>
              
              {/* Refresh Button */}
              <Button 
                variant="outline" 
                size="sm" 
                onClick={handleManualRefresh}
                disabled={isLoading}
              >
                <RefreshCw className={cn("h-4 w-4", isLoading && "animate-spin")} />
              </Button>
            </div>
          </div>
        </div>
      </div>

      {/* Main Content */}
      <div className="container mx-auto px-4 py-8 space-y-8">
        {/* Connection Error Alert */}
        {!isConnected && (
          <Alert className="border-fog-error/20 bg-fog-error/5">
            <AlertTriangle className="h-4 w-4" />
            <AlertDescription>
              <strong>Backend Connection Failed</strong>
              <br />
              Unable to connect to the Flask fog node backend. Please ensure the backend is running on http://localhost:5000
            </AlertDescription>
          </Alert>
        )}

        {/* Overview Metrics */}
        {metrics && (
          <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-4 gap-6">
            <HealthMetricCard
              title="Total Records"
              value={metrics.totalRecords.toLocaleString()}
              icon={Database}
              status="excellent"
              description="All-time sensor data"
            />
            
            <HealthMetricCard
              title="Active Devices"
              value={metrics.activeDevices}
              icon={Users}
              status="good"
              description="Connected IoT devices"
            />
            
            <HealthMetricCard
              title="24h Activity"
              value={metrics.recentRecords}
              icon={TrendingUp}
              status={metrics.recentRecords > 0 ? "excellent" : "warning"}
              description="New records today"
            />
            
            <HealthMetricCard
              title="Anomalies (24h)"
              value={metrics.anomalies}
              icon={AlertTriangle}
              status={metrics.anomalies === 0 ? "excellent" : metrics.anomalies < 5 ? "warning" : "critical"}
              description="Detected anomalies"
            />
          </div>
        )}

        {/* Data Quality & Forwarding Metrics */}
        {metrics && (
          <div className="grid grid-cols-1 md:grid-cols-2 gap-6">
            <HealthMetricCard
              title="Average Data Quality"
              value={(metrics.avgQuality * 100).toFixed(1)}
              unit="%"
              icon={CheckCircle}
              status={
                metrics.avgQuality >= 0.8 ? "excellent" : 
                metrics.avgQuality >= 0.6 ? "good" : 
                metrics.avgQuality >= 0.4 ? "warning" : "critical"
              }
              description="24-hour average"
            />
            
            <HealthMetricCard
              title="Cloud Forwarding Rate"
              value={metrics.forwardingRate.toFixed(1)}
              unit="%"
              icon={Cloud}
              status="good"
              description="Data sent to cloud"
            />
          </div>
        )}

        {/* Main Dashboard Grid */}
        <div className="grid grid-cols-1 lg:grid-cols-3 gap-8">
          {/* Left Column - System Status */}
          <div className="lg:col-span-1">
            <SystemStatusPanel
              status={systemStatus}
              isLoading={isLoading}
              isConnected={isConnected}
              className="h-fit"
            />
          </div>
          
          {/* Right Column - Data Form */}
          <div className="lg:col-span-2">
            <SensorDataForm
              onDataSubmitted={handleDataSubmitted}
              className="h-fit"
            />
          </div>
        </div>

        {/* Recent Data Table */}
        <RecentDataTable
          refreshTrigger={refreshTrigger}
          className="w-full"
        />

        {/* Footer Info */}
        <Card className="bg-muted/20 border-dashed">
          <CardContent className="pt-6">
            <div className="text-center space-y-2">
              <div className="flex items-center justify-center space-x-2 text-sm text-muted-foreground">
                <Server className="h-4 w-4" />
                <span>FogBus-Inspired Health Monitoring System</span>
              </div>
              <p className="text-xs text-muted-foreground max-w-2xl mx-auto">
                This dashboard simulates a fog node in an IoT + Fog + Cloud architecture for health monitoring. 
                Submit sensor data using the form above to see real-time edge processing, quality assessment, 
                anomaly detection, and selective cloud forwarding in action.
              </p>
              <div className="flex items-center justify-center space-x-4 text-xs text-muted-foreground">
                <span>Backend: Flask (Python)</span>
                <span>•</span>
                <span>Frontend: React + TypeScript</span>
                <span>•</span>
                <span>Database: SQLite</span>
              </div>
            </div>
          </CardContent>
        </Card>
      </div>
    </div>
  );
};

export default Index;
