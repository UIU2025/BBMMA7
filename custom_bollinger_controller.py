import logging
from decimal import Decimal
from typing import Dict, List, Optional

from hummingbot.client.config.config_data_types import ClientFieldData
from hummingbot.core.data_type.common import OrderType, PriceType, TradeType
from hummingbot.smart_components.controllers.market_making_controller_base import (
    MarketMakingControllerBase,
    MarketMakingControllerConfigBase,
)
from hummingbot.smart_components.executors.position_executor.data_types import (
    PositionExecutorConfig,
    TripleBarrierConfig,
)
from hummingbot.smart_components.strategy_frameworks.data_types import (
    ControllerType,
    OrderLevel,
    TripleBarrierConf,
)


class CustomBollingerControllerConfig(MarketMakingControllerConfigBase):
    """
    Configuration for Custom Bollinger Bands Strategy Controller
    Compatible with Hummingbot Dashboard
    """
    strategy_name: str = "custom_bollinger"
    controller_type: ControllerType = ControllerType.MARKET_MAKING
    
    # Bollinger Bands parameters
    bb_length: int = 20
    bb_std_dev: float = 2.0
    ma7_length: int = 7
    
    # Trading parameters
    order_amount: float = 0.001
    leverage: int = 2
    
    # Triple barrier configuration
    stop_loss: float = 0.02
    take_profit: float = 0.03
    time_limit: int = 3600
    
    def update_markets(self, markets: Dict[str, set]) -> None:
        markets.update({self.connector_name: {self.trading_pair}})


class CustomBollingerController(MarketMakingControllerBase):
    """
    Custom Bollinger Bands Controller for Dashboard
    
    Buy Condition: median BB > price AND previous median BB < previous MA7
    Sell Condition: price < median BB
    """
    
    def __init__(self, config: CustomBollingerControllerConfig, *args, **kwargs):
        super().__init__(config, *args, **kwargs)
        self.config = config
        
        # Store historical data for calculations
        self.price_history: List[float] = []
        self.previous_median_bb: Optional[float] = None
        self.previous_ma7: Optional[float] = None
        
        # Track current position
        self.is_long_position: bool = False
        self.entry_price: Optional[float] = None
        self.entry_time: Optional[float] = None

    def calculate_bollinger_bands(self, prices: List[float]) -> tuple:
        """Calculate upper, middle, and lower Bollinger Bands"""
        if len(prices) < self.config.bb_length:
            return None, None, None
            
        recent_prices = prices[-self.config.bb_length:]
        
        # Calculate middle band (SMA)
        middle_band = sum(recent_prices) / len(recent_prices)
        
        # Calculate standard deviation
        variance = sum((price - middle_band) ** 2 for price in recent_prices) / len(recent_prices)
        std_dev = variance ** 0.5
        
        # Calculate upper and lower bands
        upper_band = middle_band + (self.config.bb_std_dev * std_dev)
        lower_band = middle_band - (self.config.bb_std_dev * std_dev)
        
        return upper_band, middle_band, lower_band

    def calculate_ma7(self, prices: List[float]) -> Optional[float]:
        """Calculate 7-period moving average"""
        if len(prices) < self.config.ma7_length:
            return None
        return sum(prices[-self.config.ma7_length:]) / self.config.ma7_length

    def get_current_price(self) -> Optional[float]:
        """Get current market price"""
        connector = self.market_data_provider.get_connector(self.config.connector_name)
        mid_price = connector.get_mid_price(self.config.trading_pair)
        return float(mid_price) if mid_price else None

    def process_market_data(self) -> None:
        """Process market data and generate trading signals"""
        current_price = self.get_current_price()
        if current_price is None:
            return
            
        # Update price history
        self.price_history.append(current_price)
        
        # Keep only necessary history
        max_length = max(self.config.bb_length, self.config.ma7_length) + 5
        if len(self.price_history) > max_length:
            self.price_history = self.price_history[-max_length:]
        
        # Calculate indicators
        upper_bb, median_bb, lower_bb = self.calculate_bollinger_bands(self.price_history)
        ma7 = self.calculate_ma7(self.price_history)
        
        if median_bb is None or ma7 is None:
            return
        
        # Store previous values before updating
        current_previous_median_bb = self.previous_median_bb
        current_previous_ma7 = self.previous_ma7
        
        # Update stored values
        self.previous_median_bb = median_bb
        self.previous_ma7 = ma7
        
        # Generate buy signal
        buy_condition = (
            median_bb > current_price and
            current_previous_median_bb is not None and
            current_previous_ma7 is not None and
            current_previous_median_bb < current_previous_ma7 and
            not self.is_long_position
        )
        
        # Generate sell signal
        sell_condition = (
            current_price < median_bb and
            self.is_long_position
        )
        
        # Check exit conditions first
        if self.is_long_position:
            if self.check_exit_conditions(current_price):
                return
        
        # Execute trades based on signals
        if buy_condition:
            self.execute_buy_order(current_price, median_bb, ma7)
        elif sell_condition:
            self.execute_sell_order(current_price, median_bb)

    def check_exit_conditions(self, current_price: float) -> bool:
        """Check if position should be exited"""
        if not self.is_long_position or self.entry_price is None:
            return False
            
        # Stop loss
        stop_loss_price = self.entry_price * (1 - self.config.stop_loss)
        if current_price <= stop_loss_price:
            self.execute_sell_order(current_price, 0)  # median_bb not needed for exit
            self.log_with_clock(
                logging.INFO,
                f"Stop loss triggered at {current_price:.6f}"
            )
            return True
            
        # Take profit
        take_profit_price = self.entry_price * (1 + self.config.take_profit)
        if current_price >= take_profit_price:
            self.execute_sell_order(current_price, 0)  # median_bb not needed for exit
            self.log_with_clock(
                logging.INFO,
                f"Take profit triggered at {current_price:.6f}"
            )
            return True
            
        # Time limit
        if self.entry_time and (self.current_timestamp - self.entry_time) > self.config.time_limit:
            self.execute_sell_order(current_price, 0)  # median_bb not needed for exit
            self.log_with_clock(
                logging.INFO,
                f"Time limit triggered at {current_price:.6f}"
            )
            return True
            
        return False

    def execute_buy_order(self, price: float, median_bb: float, ma7: float) -> None:
        """Execute a buy order"""
        if self.is_long_position:
            return
            
        executor_config = PositionExecutorConfig(
            timestamp=self.current_timestamp,
            connector_name=self.config.connector_name,
            trading_pair=self.config.trading_pair,
            action=TradeType.BUY,
            order_amount=Decimal(str(self.config.order_amount)),
            order_type=OrderType.MARKET,
            triple_barrier_config=TripleBarrierConfig(
                stop_loss=TripleBarrierConf(stop_loss_trail=self.config.stop_loss),
                take_profit=TripleBarrierConf(take_profit=self.config.take_profit),
                time_limit=self.config.time_limit,
            ),
            leverage=self.config.leverage,
        )
        
        self.create_position_executor(executor_config)
        self.is_long_position = True
        self.entry_price = price
        self.entry_time = self.current_timestamp
        
        self.log_with_clock(
            logging.INFO,
            f"BUY signal: Price={price:.6f}, BB_Middle={median_bb:.6f}, MA7={ma7:.6f}"
        )

    def execute_sell_order(self, price: float, median_bb: float) -> None:
        """Execute a sell order to close position"""
        if not self.is_long_position:
            return
            
        # Close the existing long position
        self.close_all_positions()
        self.is_long_position = False
        self.entry_price = None
        self.entry_time = None
        
        if median_bb > 0:  # Only log BB info if provided
            self.log_with_clock(
                logging.INFO,
                f"SELL signal: Price={price:.6f}, BB_Middle={median_bb:.6f}"
            )

    def on_order_filled(self, event):
        """Handle order filled events"""
        super().on_order_filled(event)
        
        # Update position status based on the trade
        if hasattr(event, 'trade_type'):
            if event.trade_type == TradeType.BUY:
                self.is_long_position = True
            elif event.trade_type == TradeType.SELL:
                self.is_long_position = False

    def get_executor_actions(self) -> List[OrderLevel]:
        """Get executor actions - not used in this strategy"""
        return []

    def to_format_status(self) -> List[str]:
        """Format status output for Dashboard"""
        lines = []
        lines.append(f"Strategy: {self.config.strategy_name}")
        lines.append(f"Trading Pair: {self.config.trading_pair}")
        lines.append(f"Connector: {self.config.connector_name}")
        lines.append(f"BB Length: {self.config.bb_length}, BB Std Dev: {self.config.bb_std_dev}")
        lines.append(f"MA7 Length: {self.config.ma7_length}")
        lines.append(f"Order Amount: {self.config.order_amount}")
        lines.append(f"Leverage: {self.config.leverage}")
        
        current_price = self.get_current_price()
        if current_price and len(self.price_history) >= self.config.bb_length:
            upper_bb, median_bb, lower_bb = self.calculate_bollinger_bands(self.price_history)
            ma7 = self.calculate_ma7(self.price_history)
            
            lines.append(f"Current Price: {current_price:.6f}")
            if median_bb:
                lines.append(f"BB Upper: {upper_bb:.6f}")
                lines.append(f"BB Middle: {median_bb:.6f}")
                lines.append(f"BB Lower: {lower_bb:.6f}")
            if ma7:
                lines.append(f"MA7: {ma7:.6f}")
            
            lines.append(f"Position: {'LONG' if self.is_long_position else 'NONE'}")
            
            if self.is_long_position and self.entry_price:
                pnl_pct = ((current_price - self.entry_price) / self.entry_price) * 100
                lines.append(f"Entry Price: {self.entry_price:.6f}")
                lines.append(f"P&L: {pnl_pct:+.2f}%")
        
        return lines