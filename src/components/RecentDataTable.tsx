/**
 * Recent Data Table Component
 * Displays recent sensor data from the fog node
 */

import { useState, useEffect } from "react";
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import { Button } from "@/components/ui/button";
import { Badge } from "@/components/ui/badge";
import { Skeleton } from "@/components/ui/skeleton";
import {
  Table,
  TableBody,
  TableCell,
  TableHead,
  TableHeader,
  TableRow,
} from "@/components/ui/table";
import { cn } from "@/lib/utils";
import { 
  RefreshCw, 
  Database, 
  Thermometer, 
  Heart, 
  Activity, 
  Droplets,
  AlertTriangle,
  CheckCircle,
  Cloud,
  Eye
} from "lucide-react";
import { 
  fogNodeAPI, 
  SensorData, 
  LatestDataResponse, 
  formatTimestamp, 
  getHealthStatus,
  formatHealthMetrics 
} from "@/lib/api";
import { useToast } from "@/hooks/use-toast";

interface RecentDataTableProps {
  refreshTrigger?: number;
  className?: string;
}

export function RecentDataTable({ refreshTrigger, className }: RecentDataTableProps) {
  const [data, setData] = useState<LatestDataResponse | null>(null);
  const [isLoading, setIsLoading] = useState(true);
  const [isRefreshing, setIsRefreshing] = useState(false);
  const { toast } = useToast();

  const fetchData = async (showRefreshingState = false) => {
    if (showRefreshingState) {
      setIsRefreshing(true);
    } else {
      setIsLoading(true);
    }

    try {
      const response = await fogNodeAPI.getLatestSensorData(20); // Get last 20 records
      setData(response);
    } catch (error) {
      console.error('Error fetching recent data:', error);
      toast({
        title: "Error",
        description: "Failed to fetch recent sensor data",
        variant: "destructive",
      });
    } finally {
      setIsLoading(false);
      setIsRefreshing(false);
    }
  };

  useEffect(() => {
    fetchData();
  }, []);

  useEffect(() => {
    if (refreshTrigger) {
      fetchData(true);
    }
  }, [refreshTrigger]);

  const handleRefresh = () => {
    fetchData(true);
  };

  const getQualityBadge = (score: number) => {
    const { status, color } = getHealthStatus(score);
    return (
      <Badge variant="outline" className={cn("text-xs", color)}>
        {(score * 100).toFixed(0)}%
      </Badge>
    );
  };

  const getStatusIcon = (isAnomaly: boolean, isForwarded: boolean) => {
    if (isAnomaly) {
      return <AlertTriangle className="h-3 w-3 text-health-warning" />;
    }
    return <CheckCircle className="h-3 w-3 text-fog-active" />;
  };

  if (isLoading) {
    return (
      <Card className={className}>
        <CardHeader>
          <CardTitle className="flex items-center space-x-2">
            <Database className="h-5 w-5" />
            <span>Recent Sensor Data</span>
          </CardTitle>
        </CardHeader>
        <CardContent>
          <div className="space-y-3">
            {[...Array(5)].map((_, i) => (
              <div key={i} className="flex space-x-4">
                <Skeleton className="h-4 w-24" />
                <Skeleton className="h-4 w-32" />
                <Skeleton className="h-4 w-20" />
                <Skeleton className="h-4 w-16" />
              </div>
            ))}
          </div>
        </CardContent>
      </Card>
    );
  }

  return (
    <Card className={className}>
      <CardHeader>
        <div className="flex items-center justify-between">
          <CardTitle className="flex items-center space-x-2">
            <Database className="h-5 w-5" />
            <span>Recent Sensor Data</span>
            {data && (
              <Badge variant="outline" className="ml-2">
                {data.records_returned} records
              </Badge>
            )}
          </CardTitle>
          <Button
            variant="outline"
            size="sm"
            onClick={handleRefresh}
            disabled={isRefreshing}
          >
            <RefreshCw className={cn("h-4 w-4", isRefreshing && "animate-spin")} />
          </Button>
        </div>
      </CardHeader>

      <CardContent>
        {!data || data.records_returned === 0 ? (
          <div className="text-center py-8 text-muted-foreground">
            <Database className="h-8 w-8 mx-auto mb-2 opacity-50" />
            <p>No sensor data available</p>
            <p className="text-sm">Submit some data using the form above</p>
          </div>
        ) : (
          <div className="overflow-x-auto">
            <Table>
              <TableHeader>
                <TableRow>
                  <TableHead>Device</TableHead>
                  <TableHead>Timestamp</TableHead>
                  <TableHead>Health Metrics</TableHead>
                  <TableHead>Quality</TableHead>
                  <TableHead>Status</TableHead>
                  <TableHead>Cloud</TableHead>
                </TableRow>
              </TableHeader>
              <TableBody>
                {data.sensor_data.map((record) => {
                  const metrics = formatHealthMetrics(record);
                  
                  return (
                    <TableRow key={record.id} className="hover:bg-muted/50">
                      <TableCell>
                        <div className="space-y-1">
                          <div className="font-mono text-sm">{record.device_id}</div>
                          {record.patient_id && (
                            <div className="text-xs text-muted-foreground">
                              Patient: {record.patient_id}
                            </div>
                          )}
                        </div>
                      </TableCell>
                      
                      <TableCell>
                        <div className="space-y-1">
                          <div className="text-sm">
                            {record.timestamp ? formatTimestamp(record.timestamp) : 'N/A'}
                          </div>
                          {record.received_at && (
                            <div className="text-xs text-muted-foreground">
                              Received: {formatTimestamp(record.received_at)}
                            </div>
                          )}
                        </div>
                      </TableCell>
                      
                      <TableCell>
                        <div className="space-y-1 max-w-xs">
                          {metrics.temperature && (
                            <div className="flex items-center space-x-1 text-xs">
                              <Thermometer className="h-3 w-3" />
                              <span>{metrics.temperature}</span>
                            </div>
                          )}
                          {metrics.heartRate && (
                            <div className="flex items-center space-x-1 text-xs">
                              <Heart className="h-3 w-3" />
                              <span>{metrics.heartRate}</span>
                            </div>
                          )}
                          {metrics.bloodPressure && (
                            <div className="flex items-center space-x-1 text-xs">
                              <Activity className="h-3 w-3" />
                              <span>{metrics.bloodPressure}</span>
                            </div>
                          )}
                          {metrics.oxygenSaturation && (
                            <div className="flex items-center space-x-1 text-xs">
                              <Droplets className="h-3 w-3" />
                              <span>{metrics.oxygenSaturation}</span>
                            </div>
                          )}
                          {!metrics.temperature && !metrics.heartRate && !metrics.bloodPressure && !metrics.oxygenSaturation && (
                            <span className="text-xs text-muted-foreground">No metrics</span>
                          )}
                        </div>
                      </TableCell>
                      
                      <TableCell>
                        {record.data_quality_score !== undefined ? 
                          getQualityBadge(record.data_quality_score) : 
                          <span className="text-xs text-muted-foreground">N/A</span>
                        }
                      </TableCell>
                      
                      <TableCell>
                        <div className="flex items-center space-x-1">
                          {getStatusIcon(record.is_anomaly || false, record.is_forwarded_to_cloud || false)}
                          <span className="text-xs">
                            {record.is_anomaly ? 'Anomaly' : 'Normal'}
                          </span>
                        </div>
                      </TableCell>
                      
                      <TableCell>
                        {record.is_forwarded_to_cloud ? (
                          <Badge variant="outline" className="text-xs text-primary">
                            <Cloud className="h-3 w-3 mr-1" />
                            Forwarded
                          </Badge>
                        ) : (
                          <Badge variant="outline" className="text-xs text-muted-foreground">
                            Local
                          </Badge>
                        )}
                      </TableCell>
                    </TableRow>
                  );
                })}
              </TableBody>
            </Table>
          </div>
        )}
      </CardContent>
    </Card>
  );
}