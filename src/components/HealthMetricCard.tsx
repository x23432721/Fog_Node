/**
 * Health Metric Card Component
 * Displays individual health metrics with status indicators
 */

import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import { Badge } from "@/components/ui/badge";
import { cn } from "@/lib/utils";
import { LucideIcon } from "lucide-react";

interface HealthMetricCardProps {
  title: string;
  value: string | number;
  unit?: string;
  icon: LucideIcon;
  status: 'excellent' | 'good' | 'warning' | 'critical' | 'unknown';
  trend?: 'up' | 'down' | 'stable';
  className?: string;
  description?: string;
}

const statusConfig = {
  excellent: {
    color: 'text-health-excellent',
    bgColor: 'bg-health-excellent/10',
    borderColor: 'border-health-excellent/20',
    label: 'Excellent'
  },
  good: {
    color: 'text-health-good',
    bgColor: 'bg-health-good/10', 
    borderColor: 'border-health-good/20',
    label: 'Good'
  },
  warning: {
    color: 'text-health-warning',
    bgColor: 'bg-health-warning/10',
    borderColor: 'border-health-warning/20',
    label: 'Warning'
  },
  critical: {
    color: 'text-health-critical',
    bgColor: 'bg-health-critical/10',
    borderColor: 'border-health-critical/20',
    label: 'Critical'
  },
  unknown: {
    color: 'text-muted-foreground',
    bgColor: 'bg-muted/10',
    borderColor: 'border-muted/20',
    label: 'No Data'
  }
};

export function HealthMetricCard({
  title,
  value,
  unit,
  icon: Icon,
  status,
  trend,
  className,
  description
}: HealthMetricCardProps) {
  const config = statusConfig[status];
  
  return (
    <Card className={cn(
      "relative overflow-hidden transition-all duration-300 hover:shadow-card",
      config.bgColor,
      config.borderColor,
      "border-2",
      className
    )}>
      <CardHeader className="flex flex-row items-center justify-between space-y-0 pb-2">
        <CardTitle className="text-sm font-medium text-muted-foreground">
          {title}
        </CardTitle>
        <div className={cn("p-2 rounded-full", config.bgColor)}>
          <Icon className={cn("h-4 w-4", config.color)} />
        </div>
      </CardHeader>
      
      <CardContent>
        <div className="flex items-center justify-between">
          <div className="space-y-1">
            <div className="flex items-baseline space-x-1">
              <span className="text-2xl font-bold">
                {typeof value === 'number' ? value.toFixed(1) : value}
              </span>
              {unit && (
                <span className="text-sm text-muted-foreground">{unit}</span>
              )}
            </div>
            
            {description && (
              <p className="text-xs text-muted-foreground">{description}</p>
            )}
          </div>
          
          <div className="flex flex-col items-end space-y-1">
            <Badge 
              variant="outline" 
              className={cn(
                "text-xs",
                config.color,
                config.borderColor
              )}
            >
              {config.label}
            </Badge>
            
            {trend && (
              <div className={cn(
                "flex items-center text-xs",
                trend === 'up' ? 'text-health-good' : 
                trend === 'down' ? 'text-health-critical' : 
                'text-muted-foreground'
              )}>
                {trend === 'up' && '↗'} 
                {trend === 'down' && '↘'}
                {trend === 'stable' && '→'}
              </div>
            )}
          </div>
        </div>
      </CardContent>
    </Card>
  );
}