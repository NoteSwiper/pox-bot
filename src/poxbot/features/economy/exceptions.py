class EconomyError(Exception):
    pass


class ItemNotFoundError(EconomyError):
    pass


class ItemUnavailableError(EconomyError):
    pass


class InsufficientBalanceError(EconomyError):
    pass


class InsufficientInventoryError(EconomyError):
    pass


class InvalidAmountError(EconomyError):
    pass
