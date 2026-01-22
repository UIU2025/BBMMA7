# Dashboard Installation Guide

To make your custom Bollinger Bands strategy work with Hummingbot Dashboard, follow these steps:

## 🎯 Option 1: Dashboard-Ready Controller (Recommended)

### Files Created:
- **`custom_bollinger_controller.py`** - Dashboard-compatible controller
- **`conf_custom_bollinger_dashboard.yml`** - Dashboard configuration

### Installation Steps:

1. **Install the Controller**
```bash
# Copy controller to hummingbot directory
cp custom_bollinger_controller.py ~/hummingbot/hummingbot/smart_components/controllers/
```

2. **Register the Controller**
```bash
# Navigate to hummingbot directory
cd ~/hummingbot

# Edit the controller registry file
nano hummingbot/smart_components/controllers/__init__.py
```

Add this line to the imports section:
```python
from .custom_bollinger_controller import CustomBollingerController, CustomBollingerControllerConfig
```

3. **Compile Hummingbot**
```bash
# Recompile hummingbot to include new controller
./compile
```

4. **Start Dashboard**
```bash
# Start Hummingbot Dashboard
./start --ui
```

5. **Configure Strategy in Dashboard**
- Open web browser to `http://localhost:8080`
- Go to "Strategies" tab
- Select "Create New Strategy"
- Choose "Market Making" type
- Import the configuration file `conf_custom_bollinger_dashboard.yml`

## 🎯 Option 2: Script-Based Strategy (CLI Only)

If you prefer using the CLI version instead of Dashboard:

### Files:
- **`custom_bollinger_script.py`** - Script-based strategy
- **`conf_custom_bollinger_ascendex_btc.yml`** - CLI configuration

### Installation:
```bash
# Copy script and config
cp custom_bollinger_script.py ~/hummingbot/scripts/
cp conf_custom_bollinger_ascendex_btc.yml ~/hummingbot/conf/

# Run via CLI
./start --script custom_bollinger_script.py --conf conf_custom_bollinger_ascendex_btc.yml
```

## 🔧 Dashboard Configuration

Once the controller is installed, you can configure the strategy in Dashboard:

### Basic Settings:
- **Exchange**: AscendEX
- **Pair**: BTC-USDT
- **BB Length**: 20
- **BB Std Dev**: 2.0
- **MA7 Length**: 7

### Risk Management:
- **Order Amount**: 0.001 BTC
- **Leverage**: 2x
- **Stop Loss**: 2%
- **Take Profit**: 3%
- **Time Limit**: 1 hour

### Advanced Settings:
- **Position Mode**: ONEWAY
- **Executor Refresh**: 30 seconds
- **Cooldown Time**: 15 seconds

## 📊 Dashboard Features Available

With the Dashboard version, you get:

✅ **Real-time Monitoring**
- Live price charts
- Bollinger Bands visualization
- Position tracking
- P&L monitoring

✅ **Control Features**
- Start/stop strategy
- Adjust parameters on the fly
- Manual position closing
- Emergency stop

✅ **Backtesting**
- Historical data testing
- Performance metrics
- Parameter optimization

✅ **Alerts**
- Stop loss/take profit notifications
- Error notifications
- Performance alerts

## 🚨 Important Notes

1. **Compilation Required**: After installing the controller, you must recompile Hummingbot
2. **Backup First**: Always backup your hummingbot directory before making changes
3. **Test First**: Use the backtesting feature before going live
4. **API Keys**: Dashboard will use your existing AscendEX credentials

## 🔍 Troubleshooting

### Controller Not Showing in Dashboard:
1. Ensure you've recompiled Hummingbot
2. Check the __init__.py file has the correct import
3. Verify controller file is in the right directory

### Import Errors:
1. Check file permissions
2. Ensure all dependencies are installed
3. Restart Hummingbot completely

### Configuration Issues:
1. Validate YAML syntax
2. Check parameter names match controller expectations
3. Ensure trading pair format is correct for AscendEX

## 📈 Performance Tips

1. **Start Small**: Use 0.001 BTC initially
2. **Monitor Closely**: Watch first few trades
3. **Adjust Parameters**: Optimize based on market conditions
4. **Regular Backtests**: Test new parameter combinations

## 🎛️ Dashboard UI Preview

When you load the strategy in Dashboard, you'll see:

```
Strategy: Custom Bollinger Bands
├── Market Data
│   ├── Current Price: $43,250.00
│   ├── BB Upper: $44,100.00
│   ├── BB Middle: $43,250.00
│   ├── BB Lower: $42,400.00
│   └── MA7: $43,180.00
├── Position
│   ├── Status: LONG
│   ├── Entry Price: $43,200.00
│   └── P&L: +0.12%
└── Risk Management
    ├── Stop Loss: $42,336.00 (-2%)
    ├── Take Profit: $44,496.00 (+3%)
    └── Time Limit: 45m remaining
```

This gives you complete visibility and control over your strategy execution!